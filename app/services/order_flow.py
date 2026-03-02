"""
Order Flow Service – State Machine Orchestrator
================================================
The central brain of the system. Handles every incoming WhatsApp message
and advances the order state machine deterministically.

NO AI is invoked here except via prescription_ai.extract_prescription()
when the user uploads a prescription image.
"""
import logging
import os
import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.state_machine import OrderEvent, OrderStatus, transition, is_terminal
from app.models.order import Order
from app.schemas.webhook import WAMessage
from app.services import whatsapp as wa_svc
from app.services.medicine_matching import match_medicine
from app.services.prescription_ai import extract_prescription

logger = logging.getLogger(__name__)


async def handle_incoming_message(db: AsyncSession, message: WAMessage) -> None:
    """Entry point: route an inbound WhatsApp message to the correct handler."""
    phone = message.from_
    msg_type = message.type

    logger.info("Incoming message from %s type=%s", phone, msg_type)

    # Load the user's active (non-terminal) order, or create one
    order = await _get_active_order(db, phone)

    if msg_type == "text":
        text = (message.text.body if message.text else "").strip()
        await _handle_text(db, order, phone, text)

    elif msg_type == "image":
        image_id = message.image.id if message.image else None
        await _handle_image(db, order, phone, image_id)

    else:
        await wa_svc.send_message(
            phone,
            "Sorry, I can only handle text messages and prescription images right now.",
        )


# ── Text message handler ──────────────────────────────────────────────────────

async def _handle_text(db: AsyncSession, order: Order, phone: str, text: str) -> None:
    status = OrderStatus(order.order_status)

    # Universal cancel
    if text.lower() in ("cancel", "stop"):
        try:
            order.order_status = transition(status, OrderEvent.CANCEL).value
            await db.commit()
            await wa_svc.send_message(phone, "Your order has been cancelled. Type anything to start a new order.")
        except ValueError:
            await wa_svc.send_message(phone, "Your order cannot be cancelled at this stage. Please contact us.")
        return

    if status == OrderStatus.INIT or is_terminal(status):
        if is_terminal(status):
            # Start fresh
            order = await _create_order(db, phone)
            status = OrderStatus.INIT

        # User is giving a medicine name
        match = await match_medicine(db, text)

        if match.status in ("exact", "auto"):
            med = match.matched
            order.medicine_id = med.id
            order.order_status = transition(status, OrderEvent.MEDICINE_INPUT).value
            await db.commit()

            # Now check inventory
            if med.stock_quantity <= 0:
                await wa_svc.send_message(
                    phone,
                    f"Sorry, *{med.name}* is currently out of stock. "
                    "We'll notify you when it's available.",
                )
                order.order_status = OrderStatus.CANCELLED.value
                await db.commit()
                return

            order.order_status = OrderStatus.CHECK_INVENTORY.value
            await db.commit()

            if med.prescription_required:
                order.order_status = transition(
                    OrderStatus.CHECK_INVENTORY, OrderEvent.PRESCRIPTION_REQUIRED
                ).value
                order.prescription_status = "pending"
                await db.commit()
                await wa_svc.send_message(
                    phone,
                    f"*{med.name}* requires a valid prescription. "
                    "Please upload a clear photo of your prescription.",
                )
            else:
                order.order_status = transition(
                    OrderStatus.CHECK_INVENTORY, OrderEvent.INVENTORY_OK
                ).value
                await db.commit()
                await wa_svc.send_message(
                    phone,
                    f"✅ *{med.name}* is available at ₹{med.price}.\n"
                    "How many units do you need? (reply with a number)",
                )

        elif match.status == "suggestions":
            names = "\n".join(
                f"{i+1}. {m.name}" for i, m in enumerate(match.suggestions)
            )
            await wa_svc.send_message(
                phone,
                f"I couldn't find an exact match for *{text}*. Did you mean:\n\n{names}\n\n"
                "Please reply with the exact medicine name.",
            )
        else:
            await wa_svc.send_message(
                phone,
                f"Sorry, I couldn't find *{text}* in our inventory. "
                "Please check the spelling or contact us for help.",
            )

    elif status == OrderStatus.COLLECT_ADDRESS:
        order.address = text
        order.order_status = transition(status, OrderEvent.ADDRESS_PROVIDED).value
        await db.commit()
        await wa_svc.send_message(
            phone,
            "Got your address! Please choose payment mode:\n"
            "1. Cash on Delivery (reply *COD*)\n"
            "2. Online Payment (reply *ONLINE*)",
        )

    elif status == OrderStatus.COLLECT_PAYMENT:
        mode = text.upper()
        if mode not in ("COD", "ONLINE"):
            await wa_svc.send_message(phone, "Please reply with *COD* or *ONLINE*.")
            return
        order.payment_mode = mode
        order.order_status = transition(status, OrderEvent.PAYMENT_PROVIDED).value
        await db.commit()
        await wa_svc.send_message(
            phone,
            "🎉 Your order is *confirmed*! Our team will contact you shortly.\n"
            f"Order ID: `{order.id}`",
        )

    elif status == OrderStatus.WAITING_FOR_PRESCRIPTION:
        await wa_svc.send_message(
            phone,
            "We're waiting for your prescription image. "
            "Please upload a clear photo of your prescription.",
        )

    elif status == OrderStatus.WAITING_FOR_APPROVAL:
        await wa_svc.send_message(
            phone,
            "Your prescription is being reviewed by our pharmacist. "
            "We'll notify you once it's approved.",
        )

    elif status == OrderStatus.APPROVED:
        # Re-prompt for address
        await wa_svc.send_message(phone, "Please reply with your delivery address.")

    else:
        await wa_svc.send_message(phone, "Your order is being processed. We'll keep you updated!")


# ── Image message handler ─────────────────────────────────────────────────────

async def _handle_image(
    db: AsyncSession, order: Order, phone: str, image_id: str | None
) -> None:
    status = OrderStatus(order.order_status)

    if status not in (OrderStatus.WAITING_FOR_PRESCRIPTION, OrderStatus.INIT):
        await wa_svc.send_message(
            phone,
            "We received your image, but we're not expecting a prescription at this stage. "
            "Please continue with your order.",
        )
        return

    if not image_id:
        await wa_svc.send_message(phone, "We couldn't process your image. Please try again.")
        return

    await wa_svc.send_message(phone, "📋 Received your prescription. Analyzing it now…")

    try:
        image_bytes = await wa_svc.download_media(image_id)

        # Save image locally
        os.makedirs(settings.UPLOADS_DIR, exist_ok=True)
        filename = f"{uuid.uuid4()}.jpg"
        filepath = os.path.join(settings.UPLOADS_DIR, filename)
        with open(filepath, "wb") as f:
            f.write(image_bytes)
        order.prescription_url = filepath

        if status == OrderStatus.WAITING_FOR_PRESCRIPTION:
            # User uploaded prescription for a medicine they typed
            order.order_status = transition(status, OrderEvent.PRESCRIPTION_UPLOADED).value
            order.prescription_status = "pending"
            await db.commit()
            await wa_svc.send_message(
                phone,
                "✅ Prescription received! Our pharmacist will review it shortly. "
                "We'll notify you once approved.",
            )

        elif status == OrderStatus.INIT:
            # User uploaded prescription directly without typing a medicine name
            extracted = await extract_prescription(image_bytes)
            medicine_name = extracted.get("medicine_name")
            quantity = extracted.get("quantity", "1")

            if not medicine_name:
                await wa_svc.send_message(
                    phone,
                    "We couldn't read the medicine name from your prescription. "
                    "Please type the medicine name manually.",
                )
                return

            # Run through matching engine
            match = await match_medicine(db, medicine_name)
            if match.status in ("exact", "auto"):
                med = match.matched
                order.medicine_id = med.id
                try:
                    order.quantity = max(1, int(quantity))
                except (ValueError, TypeError):
                    order.quantity = 1

                order.order_status = OrderStatus.WAITING_FOR_APPROVAL.value
                order.prescription_status = "pending"
                await db.commit()
                await wa_svc.send_message(
                    phone,
                    f"📋 Extracted from prescription:\n"
                    f"Medicine: *{med.name}*\nQuantity: {order.quantity}\n\n"
                    "Our pharmacist will review your prescription shortly.",
                )
            else:
                await wa_svc.send_message(
                    phone,
                    f"We extracted *{medicine_name}* from your prescription, "
                    "but couldn't find it in our inventory. "
                    "Please type the medicine name manually.",
                )

    except Exception as exc:
        logger.exception("Error processing prescription image: %s", exc)
        await wa_svc.send_message(
            phone,
            "Sorry, we had trouble processing your prescription. Please try again.",
        )


# ── DB helpers ────────────────────────────────────────────────────────────────

async def _get_active_order(db: AsyncSession, phone: str) -> Order:
    """Load the most recent non-terminal order for a phone, or create one."""
    terminal_statuses = [
        OrderStatus.DELIVERED.value,
        OrderStatus.REJECTED.value,
        OrderStatus.CANCELLED.value,
    ]
    result = await db.execute(
        select(Order)
        .where(Order.user_phone == phone)
        .where(Order.order_status.notin_(terminal_statuses))
        .order_by(Order.created_at.desc())
        .limit(1)
    )
    order = result.scalar_one_or_none()
    if order is None:
        order = await _create_order(db, phone)
    return order


async def _create_order(db: AsyncSession, phone: str) -> Order:
    order = Order(
        user_phone=phone,
        order_status=OrderStatus.INIT.value,
        prescription_status="not_required",
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    db.add(order)
    await db.commit()
    await db.refresh(order)
    await wa_svc.send_message(
        phone,
        "👋 Welcome to *Balaji Medicos*!\n\n"
        "Please type the name of the medicine you need, "
        "or upload a prescription image.",
    )
    return order
