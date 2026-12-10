from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String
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

CHANNEL_STOREFRONT = "storefront"
CHANNEL_PARTNER = "partner"


class Ticket(Base):
    __tablename__ = "tickets"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    event_id: Mapped[str] = mapped_column(ForeignKey("events.id"), index=True)
    status: Mapped[str] = mapped_column(String(20), default=TICKET_PENDING)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    # F03
    code: Mapped[str] = mapped_column(String(8), unique=True)
    price_cents: Mapped[int] = mapped_column(Integer)
    buyer_email: Mapped[str] = mapped_column(String(254))
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    channel: Mapped[str] = mapped_column(String(20))
    checked_in: Mapped[bool] = mapped_column(Boolean, default=False)
    checked_in_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
