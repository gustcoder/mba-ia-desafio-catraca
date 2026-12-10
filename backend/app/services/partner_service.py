from sqlalchemy.orm import Session

from app.services.event_service import EventService, EventView


class PartnerService:
    """Casos de uso da API de parceiros; compra pelo mesmo caminho da vitrine (R07)."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def list_events(self) -> list[EventView]:
        return EventService(self.db).list_on_sale()
