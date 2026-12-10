from sqlalchemy.orm import Session

from app.errors import NotFound
from app.models.ticket import CHANNEL_PARTNER, Ticket
from app.repositories.ticket_repository import TicketRepository
from app.services.event_service import EventService, EventView
from app.services.purchase_service import PurchaseResult, PurchaseService


class PartnerService:
    """Casos de uso da API de parceiros; compra pelo mesmo caminho da vitrine (R07)."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.tickets = TicketRepository(db)

    def list_events(self) -> list[EventView]:
        return EventService(self.db).list_on_sale()

    def purchase(self, event_id: str, buyer_email: str, card_number: str) -> PurchaseResult:
        # Compra de parceiro não é vinculada a conta (user_id nulo).
        return PurchaseService(self.db).purchase(
            event_id, buyer_email=buyer_email, card_number=card_number, channel=CHANNEL_PARTNER, user_id=None
        )

    def get_ticket(self, ticket_id: str) -> Ticket:
        """Ingressos de qualquer canal (vitrine ou parceiro)."""
        ticket = self.tickets.get(ticket_id)
        if ticket is None:
            raise NotFound("ticket_not_found")
        return ticket
