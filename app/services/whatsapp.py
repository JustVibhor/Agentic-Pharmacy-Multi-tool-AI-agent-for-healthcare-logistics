"""
WhatsApp Service
================
Sends text messages to users via the WhatsApp Cloud API.
"""
import logging
from typing import Any

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

_WHATSAPP_API_URL = (
    "https://graph.facebook.com/v19.0/{phone_number_id}/messages"
)


async def send_message(to_phone: str, text: str) -> dict[str, Any]:
    """
    Send a plain text WhatsApp message to a phone number.

    Args:
        to_phone: Recipient phone number in E.164 format (e.g. "919876543210")
        text:     Message body (max 4096 chars)

    Returns:
        The JSON response from the WhatsApp Cloud API.
    """
    if not settings.WHATSAPP_TOKEN or not settings.WHATSAPP_PHONE_NUMBER_ID:
        logger.warning("WhatsApp credentials not configured – skipping send.")
        return {}

    url = _WHATSAPP_API_URL.format(phone_number_id=settings.WHATSAPP_PHONE_NUMBER_ID)
    headers = {
        "Authorization": f"Bearer {settings.WHATSAPP_TOKEN}",
        "Content-Type": "application/json",
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": to_phone,
        "type": "text",
        "text": {"body": text},
    }

    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(url, json=payload, headers=headers)

    if resp.status_code not in (200, 201):
        logger.error(
            "WhatsApp API error %s for phone %s: %s",
            resp.status_code, to_phone, resp.text,
        )
    else:
        logger.info("Message sent to %s", to_phone)

    resp.raise_for_status()
    return resp.json()


async def download_media(media_id: str) -> bytes:
    """
    Download a media file (e.g. prescription image) from WhatsApp CDN.

    Args:
        media_id: WhatsApp media object ID from the webhook payload

    Returns:
        Raw image bytes.
    """
    headers = {"Authorization": f"Bearer {settings.WHATSAPP_TOKEN}"}

    async with httpx.AsyncClient(timeout=30.0) as client:
        # Step 1: get the media URL
        meta_resp = await client.get(
            f"https://graph.facebook.com/v19.0/{media_id}",
            headers=headers,
        )
        meta_resp.raise_for_status()
        media_url = meta_resp.json()["url"]

        # Step 2: download the actual bytes
        dl_resp = await client.get(media_url, headers=headers)
        dl_resp.raise_for_status()

    return dl_resp.content
