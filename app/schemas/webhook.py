"""Pydantic schemas for incoming WhatsApp Cloud API webhook payloads."""
from typing import Any, Optional
from pydantic import BaseModel


# ── Nested WhatsApp message structures ────────────────────────────────────────

class WAProfile(BaseModel):
    name: Optional[str] = None


class WAContact(BaseModel):
    profile: Optional[WAProfile] = None
    wa_id: str


class WATextBody(BaseModel):
    body: str


class WAImage(BaseModel):
    id: str
    mime_type: Optional[str] = None
    sha256: Optional[str] = None
    caption: Optional[str] = None


class WAMessage(BaseModel):
    id: str
    from_: str  # sender phone number
    timestamp: str
    type: str              # "text" | "image" | "interactive" | etc.
    text: Optional[WATextBody] = None
    image: Optional[WAImage] = None

    class Config:
        populate_by_name = True
        fields = {"from_": "from"}


class WAValue(BaseModel):
    messaging_product: str
    metadata: dict[str, Any]
    contacts: Optional[list[WAContact]] = None
    messages: Optional[list[WAMessage]] = None
    statuses: Optional[list[dict[str, Any]]] = None


class WAChange(BaseModel):
    value: WAValue
    field: str


class WAEntry(BaseModel):
    id: str
    changes: list[WAChange]


class WebhookPayload(BaseModel):
    """Top-level WhatsApp Cloud API webhook POST body."""
    object: str
    entry: list[WAEntry]
