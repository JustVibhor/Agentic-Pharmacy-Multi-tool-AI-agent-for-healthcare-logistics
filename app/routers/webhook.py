"""
WhatsApp Webhook Router
========================
GET  /webhook  – challenge verification (required by Meta)
POST /webhook  – receives incoming messages, dispatches to order flow
"""
import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.schemas.webhook import WebhookPayload
from app.services.order_flow import handle_incoming_message

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/webhook", tags=["Webhook"])


@router.get("")
async def verify_webhook(
    hub_mode: str = Query(None, alias="hub.mode"),
    hub_verify_token: str = Query(None, alias="hub.verify_token"),
    hub_challenge: str = Query(None, alias="hub.challenge"),
) -> Any:
    """
    WhatsApp Cloud API webhook verification handshake.
    Meta sends a GET request with these query params; we must echo back
    hub.challenge if the token matches.
    """
    if hub_mode == "subscribe" and hub_verify_token == settings.WHATSAPP_VERIFY_TOKEN:
        logger.info("Webhook verified successfully.")
        return int(hub_challenge)  # Must return as plain integer / string

    logger.warning("Webhook verification failed – token mismatch.")
    raise HTTPException(status_code=403, detail="Verification token mismatch")


@router.post("")
async def receive_message(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """
    Receives inbound WhatsApp messages.
    """
    try:
        raw = await request.json()
        payload = WebhookPayload(**raw)
    except Exception as exc:
        logger.error("Failed to parse webhook payload: %s", exc)
        # Always return 200 to WhatsApp or it will retry indefinitely
        return {"status": "parse_error"}

    for entry in payload.entry:
        for change in entry.changes:
            if change.field != "messages":
                continue
            messages = change.value.messages or []
            for message in messages:
                try:
                    await handle_incoming_message(db, message)
                except Exception as exc:
                    # Log but don't crash – WhatsApp needs a 200 back
                    logger.exception("Error handling message %s: %s", message.id, exc)

    return {"status": "ok"}
