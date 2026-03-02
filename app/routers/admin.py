"""
Admin Router – Pharmacist Approval Panel API
=============================================
GET  /admin/orders              – list orders pending prescription approval
POST /admin/orders/{id}/approve – approve a prescription order
POST /admin/orders/{id}/reject  – reject a prescription order
"""
import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.state_machine import OrderStatus, OrderEvent, transition
from app.models.order import Order
from app.schemas.order import OrderRead, PrescriptionDecision
from app.services.whatsapp import send_message

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/orders", response_model=list[OrderRead])
async def list_pending_orders(
    db: AsyncSession = Depends(get_db),
) -> list[Order]:
    """Return all orders currently awaiting pharmacist approval."""
    result = await db.execute(
        select(Order).where(Order.order_status == OrderStatus.WAITING_FOR_APPROVAL.value)
        .order_by(Order.created_at.asc())
    )
    return result.scalars().all()


@router.post("/orders/{order_id}/approve", response_model=OrderRead)
async def approve_order(
    order_id: UUID,
    body: PrescriptionDecision,
    db: AsyncSession = Depends(get_db),
) -> Order:
    """Pharmacist approves a prescription order."""
    order = await _get_order(db, order_id)

    # Advance state machine
    try:
        new_status = transition(
            OrderStatus(order.order_status),
            OrderEvent.PHARMACIST_APPROVED,
        )
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))

    order.order_status = new_status.value
    order.prescription_status = "approved"
    await db.commit()
    await db.refresh(order)

    # Notify user via WhatsApp
    await send_message(
        order.user_phone,
        "✅ Your prescription has been approved by our pharmacist! "
        "Please reply with your delivery address to proceed.",
    )

    logger.info("Order %s approved by pharmacist.", order_id)
    return order


@router.post("/orders/{order_id}/reject", response_model=OrderRead)
async def reject_order(
    order_id: UUID,
    body: PrescriptionDecision,
    db: AsyncSession = Depends(get_db),
) -> Order:
    """Pharmacist rejects a prescription order."""
    order = await _get_order(db, order_id)

    try:
        new_status = transition(
            OrderStatus(order.order_status),
            OrderEvent.PHARMACIST_REJECTED,
        )
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))

    order.order_status = new_status.value
    order.prescription_status = "rejected"
    await db.commit()
    await db.refresh(order)

    note = body.note or "The prescription did not meet our requirements."
    await send_message(
        order.user_phone,
        f"❌ Sorry, your prescription was rejected by our pharmacist.\n"
        f"Reason: {note}\n\n"
        "Please contact us for assistance.",
    )

    logger.info("Order %s rejected by pharmacist.", order_id)
    return order


# ── Helpers ───────────────────────────────────────────────────────────────────

async def _get_order(db: AsyncSession, order_id: UUID) -> Order:
    result = await db.execute(select(Order).where(Order.id == order_id))
    order = result.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order
