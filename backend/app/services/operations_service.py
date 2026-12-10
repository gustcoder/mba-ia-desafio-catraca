"""Operação do evento na porta e no painel (F07: R10, R12, R13)."""

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.models.event import EVENT_CANCELLED
from app.models.ticket import TICKET_CONFIRMED
from app.models.user import User
from app.repositories.ticket_repository import TicketRepository
from app.services.event_service import EventService
from app.services.ticket_codes import normalize_code

CHECKIN_MESSAGES = {
    "invalid": "Ingresso inválido para este evento",
    "event_cancelled": "Evento cancelado",
    "not_confirmed": "Ingresso não confirmado",
    "already_used": "Ingresso já utilizado",
    "admitted": "Entrada liberada",
}


@dataclass(frozen=True)
class CheckinResult:
    result: str

    @property
    def message(self) -> str:
        return CHECKIN_MESSAGES[self.result]


@dataclass(frozen=True)
class Dashboard:
    confirmed: int
    pending: int
    check_ins: int
    available_seats: int
    revenue_cents: int
    refunded: int


class OperationsService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.events = EventService(db)
        self.tickets = TicketRepository(db)

    def check_in(self, organizer: User, event_id: str, raw_code: str) -> CheckinResult:
        event = self.events.get_owned(organizer, event_id).event  # outro dono → 404 (R13)
        result = self._evaluate(event, normalize_code(raw_code), admit=True)
        self.db.commit()
        return result

    def _evaluate(self, event, code: str, admit: bool) -> CheckinResult:
        # R10: a primeira situação verdadeira, nesta ordem, define a mensagem.
        ticket = self.tickets.get_by_code(code) if code else None
        if ticket is None or ticket.event_id != event.id:
            return CheckinResult("invalid")
        if event.status == EVENT_CANCELLED:
            return CheckinResult("event_cancelled")
        if ticket.status != TICKET_CONFIRMED:
            return CheckinResult("not_confirmed")
        if ticket.checked_in:
            return CheckinResult("already_used")
        if not admit:
            # Reavaliação após perder a corrida: outra porta usou o ingresso primeiro.
            return CheckinResult("already_used")
        if self.tickets.check_in_if_eligible(ticket.id):
            return CheckinResult("admitted")
        # Perdeu a corrida para outra validação (ou o status mudou): reavalia uma vez com o estado atual.
        self.db.expire(ticket)
        self.db.refresh(event)
        return self._evaluate(event, code, admit=False)

    def dashboard(self, organizer: User, event_id: str) -> Dashboard:
        view = self.events.get_owned(organizer, event_id)  # R13
        counts = self.tickets.dashboard_counts(event_id)
        return Dashboard(
            confirmed=counts.confirmed,
            pending=counts.pending,
            check_ins=counts.check_ins,
            available_seats=view.available,  # R05 (cancelado = 0)
            revenue_cents=counts.revenue_cents,
            refunded=counts.refunded,
        )
