from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.event import Event
from app.models.ticket import TICKET_PENDING, Ticket
from app.repositories.charge_repository import ChargeRepository

# ChargeRepository mudou para charge_repository (F04); reexportado para os imports existentes.
__all__ = ["ChargeRepository", "TicketRepository"]


class TicketRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, ticket: Ticket) -> Ticket:
        self.db.add(ticket)
        self.db.flush()
        return ticket

    def get(self, ticket_id: str) -> Ticket | None:
        return self.db.get(Ticket, ticket_id)

    def get_by_code(self, code: str) -> Ticket | None:
        return self.db.scalar(select(Ticket).where(Ticket.code == code))

    def list_by_user_with_event(self, user_id: str) -> list[tuple[Ticket, Event]]:
        rows = self.db.execute(
            select(Ticket, Event)
            .join(Event, Event.id == Ticket.event_id)
            .where(Ticket.user_id == user_id)
            .order_by(Ticket.created_at.desc())
        ).all()
        return [(t, e) for t, e in rows]

    def transition_if_pending(self, ticket_id: str, status: str) -> bool:
        """Resposta do gateway: só muda o ingresso se ele ainda estiver pendente (ADR-0003, R11)."""
        result = self.db.execute(
            update(Ticket)
            .where(Ticket.id == ticket_id, Ticket.status == TICKET_PENDING)
            .values(status=status)
            .execution_options(synchronize_session=False)
        )
        return result.rowcount == 1

    def bulk_transition(self, event_id: str, from_status: str, to_status: str) -> int:
        """Cancelamento (R11): muda de uma vez todos os ingressos do evento num status."""
        result = self.db.execute(
            update(Ticket)
            .where(Ticket.event_id == event_id, Ticket.status == from_status)
            .values(status=to_status)
            .execution_options(synchronize_session=False)
        )
        return result.rowcount
