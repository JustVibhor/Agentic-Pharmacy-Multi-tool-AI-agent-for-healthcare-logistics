import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.core.state_machine import OrderStatus


class Order(Base):
    __tablename__ = "orders"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_phone = Column(String, nullable=False, index=True)
    medicine_id = Column(UUID(as_uuid=True), ForeignKey("medicines.id", ondelete="RESTRICT"), nullable=True)
    quantity = Column(Integer, nullable=False, default=1)

    # Prescription
    prescription_url = Column(String, nullable=True)
    prescription_status = Column(String, nullable=False, default="not_required")
    # prescription_status values: not_required | pending | approved | rejected

    # Delivery
    address = Column(String, nullable=True)
    payment_mode = Column(String, nullable=True)
    # payment_mode values: cod | online

    # State machine
    order_status = Column(String, nullable=False, default=OrderStatus.INIT.value, index=True)

    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), nullable=False,
                        default=lambda: datetime.now(timezone.utc),
                        onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    medicine = relationship("Medicine", back_populates="orders")

    def __repr__(self) -> str:
        return f"<Order id={self.id} phone={self.user_phone!r} status={self.order_status!r}>"
