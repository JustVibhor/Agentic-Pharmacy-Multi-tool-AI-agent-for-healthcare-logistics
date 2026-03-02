"""Pydantic schemas for Medicine and matching results."""
from decimal import Decimal
from typing import Optional
from uuid import UUID
from pydantic import BaseModel


class MedicineRead(BaseModel):
    id: UUID
    name: str
    stock_quantity: int
    prescription_required: bool
    price: Decimal

    class Config:
        from_attributes = True


class MedicineMatchResult(BaseModel):
    """Result returned by the medicine matching service."""
    status: str
    # status values:
    #   "exact"       – direct alias match
    #   "auto"        – fuzzy similarity > 90%
    #   "suggestions" – fuzzy similarity 70-90%
    #   "not_found"   – similarity < 70%

    matched: Optional[MedicineRead] = None          # set for exact / auto
    suggestions: Optional[list[MedicineRead]] = None  # set for suggestions
    input_text: str
