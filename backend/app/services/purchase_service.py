import re
from dataclasses import dataclass

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import Conflict, InvalidRequest, NotFound
from app.ids import new_id
from app.models.charge import CHARGE_QUEUED, Charge
from app.models.event import EVENT_PUBLISHED, Event
from app.models.ticket import TICKET_PENDING, Ticket
from app.repositories.event_repository import EventRepository
from app.repositories.ticket_repository import ChargeRepository, TicketRepository
from app.services.ticket_codes import new_ticket_code

_CARD_RE = re.compile(r"^\d{16}$")
_CODE_ATTEMPTS = 5


def is_valid_card(card_number: str) -> bool:
    return isinstance(card_number, str) and bool(_CARD_RE.fullmatch(card_number))


@dataclass(frozen=True)
class PurchaseResult:
    ticket: Ticket
    event: Event


class PurchaseService:
    """Único caminho de compra para vitrine e API de parceiros (R05, R06, R07)."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.events = EventRepository(db)
        self.tickets = TicketRepository(db)
        self.charges = ChargeRepository(db)

    def purchase(
        self, event_id: str, buyer_email: str, card_number: str, channel: str, user_id: str | None = None
    ) -> PurchaseResult:
        # 1. Cartão inválido é rejeitado antes de qualquer acesso ao banco (nenhum ingresso criado).
        if not is_valid_card(card_number):
            raise InvalidRequest("invalid_request")
        try:
            # 2. Lock da linha do evento: serializa compras, edição de lotação e cancelamento (ADR-0002).
            event = self.events.lock(event_id)
            if event is None or event.status != EVENT_PUBLISHED:
                raise NotFound("event_not_available")  # R02 / R11
            # 3. R07: ocupadas nunca passam da lotação.
            if self.events.occupied_seats(event.id) >= event.capacity:
                raise Conflict("sold_out")
            # 4. Ingresso pendente (R06) com o preço vigente agora (R03).
            ticket = self._create_ticket(event, buyer_email, channel, user_id)
            # 5. Cobrança na fila do gateway; só os 4 últimos dígitos são guardados.
            self.charges.add(
                Charge(
                    id=new_id("chg"), ticket_id=ticket.id, card_last4=card_number[-4:], status=CHARGE_QUEUED
                )
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return PurchaseResult(ticket, event)

    def _create_ticket(self, event: Event, buyer_email: str, channel: str, user_id: str | None) -> Ticket:
        for attempt in range(_CODE_ATTEMPTS):
            ticket = Ticket(
                id=new_id("tkt"),
                event_id=event.id,
                status=TICKET_PENDING,
                code=new_ticket_code(),
                price_cents=event.price_cents,
                buyer_email=buyer_email,
                user_id=user_id,
                channel=channel,
                checked_in=False,
            )
            savepoint = self.db.begin_nested()
            try:
                self.tickets.add(ticket)
                savepoint.commit()
                return ticket
            except IntegrityError:  # colisão de código (improvável): tenta outro
                savepoint.rollback()
                if attempt == _CODE_ATTEMPTS - 1:
                    raise
        raise RuntimeError("unreachable")
