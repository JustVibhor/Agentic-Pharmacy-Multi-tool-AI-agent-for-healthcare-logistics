import uuid
from sqlalchemy import Column, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base


class MedicineAlias(Base):
    __tablename__ = "medicine_aliases"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    alias = Column(String, nullable=False, unique=True, index=True)
    medicine_id = Column(UUID(as_uuid=True), ForeignKey("medicines.id", ondelete="CASCADE"), nullable=False)

    # Relationships
    medicine = relationship("Medicine", back_populates="aliases")

    def __repr__(self) -> str:
        return f"<MedicineAlias alias={self.alias!r} → medicine_id={self.medicine_id}>"
