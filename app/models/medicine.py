import uuid
from sqlalchemy import Boolean, Column, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base


class Medicine(Base):
    __tablename__ = "medicines"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False, unique=True, index=True)
    stock_quantity = Column(Integer, nullable=False, default=0)
    prescription_required = Column(Boolean, nullable=False, default=False)
    price = Column(Numeric(10, 2), nullable=False, default=0.0)

    # Relationships
    aliases = relationship("MedicineAlias", back_populates="medicine", cascade="all, delete-orphan")
    orders = relationship("Order", back_populates="medicine")

    def __repr__(self) -> str:
        return f"<Medicine id={self.id} name={self.name!r} stock={self.stock_quantity}>"
