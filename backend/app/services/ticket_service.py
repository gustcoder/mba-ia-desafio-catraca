from dataclasses import dataclass, field
from datetime import datetime

from sqlalchemy.orm import Session

from app.models.charge import CHARGE_APPLIED, CHARGE_IGNORED, OUTCOME_APPROVED, Charge
from app.models.event import Event
from app.models.ticket import TICKET_CANCELLED, TICKET_PENDING, TICKET_REFUNDED, Ticket
from app.models.user import User
from app.repositories.ticket_repository import TicketRepository


@dataclass(frozen=True)
class HistoryEntry:
    type: str
    at: datetime | None


@dataclass(frozen=True)
class TicketWithEvent:
    ticket: Ticket
    event: Event
    charge: Charge | None = None
    history: list[HistoryEntry] = field(default_factory=list)

    @property
    def card_last4(self) -> str | None:
        return self.charge.card_last4 if self.charge else None


def build_history(ticket: Ticket, event: Event, charge: Charge | None) -> list[HistoryEntry]:
    """F08: passos da compra em ordem cronológica, sem antecipar resposta ainda não aplicada (R06, R08)."""
    entries = [HistoryEntry("purchased", ticket.created_at)]
    if charge is not None and charge.status == CHARGE_APPLIED:
        kind = "payment_approved" if charge.outcome == OUTCOME_APPROVED else "payment_declined"
        entries.append(HistoryEntry(kind, charge.processed_at))
    if ticket.status == TICKET_REFUNDED:
        entries.append(HistoryEntry("event_cancelled_refunded", event.cancelled_at))
    elif ticket.status == TICKET_CANCELLED:
        entries.append(HistoryEntry("event_cancelled_unpaid", event.cancelled_at))
    if charge is not None and charge.status == CHARGE_IGNORED:
        entries.append(HistoryEntry("late_response_ignored", charge.processed_at))
    if ticket.checked_in:
        entries.append(HistoryEntry("checked_in", ticket.checked_in_at))
    # Ordem estável: purchased primeiro; os demais por horário.
    head, rest = entries[0], sorted(entries[1:], key=lambda e: e.at or ticket.created_at)
    timeline = [head, *rest]
    if ticket.status == TICKET_PENDING:
        timeline.append(HistoryEntry("awaiting_payment", None))
    return timeline


class TicketService:
    def __init__(self, db: Session) -> None:
        self.tickets = TicketRepository(db)

    def list_mine(self, user: User) -> list[TicketWithEvent]:
        """R09: só os ingressos comprados pela própria conta, com o histórico da compra (F08)."""
        return [
            TicketWithEvent(t, e, c, build_history(t, e, c))
            for t, e, c in self.tickets.list_by_user_with_event(user.id)
        ]
