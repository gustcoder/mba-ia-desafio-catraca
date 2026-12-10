from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.clock import utcnow
from app.db import Base

# Fila de cobranças do gateway (contrato F03 → F04, ADR-0003)
CHARGE_QUEUED = "queued"
CHARGE_SCHEDULED = "scheduled"
CHARGE_APPLIED = "applied"
CHARGE_IGNORED = "ignored"

OUTCOME_APPROVED = "approved"
OUTCOME_DECLINED = "declined"


class Charge(Base):
    __tablename__ = "charges"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    ticket_id: Mapped[str] = mapped_column(ForeignKey("tickets.id"), unique=True)
    card_last4: Mapped[str] = mapped_column(String(4))
    status: Mapped[str] = mapped_column(String(20), default=CHARGE_QUEUED)
    outcome: Mapped[str | None] = mapped_column(String(20), nullable=True)
    respond_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
