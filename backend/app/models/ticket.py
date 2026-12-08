from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.clock import utcnow
from app.db import Base

TICKET_PENDING = "pending"
TICKET_CONFIRMED = "confirmed"
TICKET_DECLINED = "declined"
TICKET_CANCELLED = "cancelled"
TICKET_REFUNDED = "refunded"

# R05: vagas ocupadas = pendentes + confirmados
OCCUPYING_STATUSES = (TICKET_PENDING, TICKET_CONFIRMED)


class Ticket(Base):
    __tablename__ = "tickets"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    event_id: Mapped[str] = mapped_column(ForeignKey("events.id"), index=True)
    status: Mapped[str] = mapped_column(String(20), default=TICKET_PENDING)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
