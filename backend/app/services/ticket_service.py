from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.models.event import Event
from app.models.ticket import Ticket
from app.models.user import User
from app.repositories.ticket_repository import TicketRepository


@dataclass(frozen=True)
class TicketWithEvent:
    ticket: Ticket
    event: Event


class TicketService:
    def __init__(self, db: Session) -> None:
        self.tickets = TicketRepository(db)

    def list_mine(self, user: User) -> list[TicketWithEvent]:
        """R09: só os ingressos comprados pela própria conta."""
        return [TicketWithEvent(t, e) for t, e in self.tickets.list_by_user_with_event(user.id)]
