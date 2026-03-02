"""Pydantic schemas for Order read/write."""
from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel


class OrderRead(BaseModel):
    id: UUID
    user_phone: str
    medicine_id: Optional[UUID] = None
    quantity: int
    prescription_url: Optional[str] = None
    prescription_status: str
    address: Optional[str] = None
    payment_mode: Optional[str] = None
    order_status: str
    created_at: datetime

    class Config:
        from_attributes = True


class PrescriptionDecision(BaseModel):
    """Body for pharmacist approve / reject endpoints."""
    note: Optional[str] = None  # Optional rejection reason
