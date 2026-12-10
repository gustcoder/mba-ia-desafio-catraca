from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.charge import Charge
from app.models.event import Event
from app.models.ticket import Ticket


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


class ChargeRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, charge: Charge) -> Charge:
        self.db.add(charge)
        self.db.flush()
        return charge

    def get_by_ticket(self, ticket_id: str) -> Charge | None:
        return self.db.scalar(select(Charge).where(Charge.ticket_id == ticket_id))
