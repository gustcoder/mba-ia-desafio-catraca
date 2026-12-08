from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.event import EVENT_PUBLISHED, Event
from app.models.ticket import OCCUPYING_STATUSES, Ticket


def _occupied_subquery():
    return (
        select(Ticket.event_id, func.count().label("occupied"))
        .where(Ticket.status.in_(OCCUPYING_STATUSES))
        .group_by(Ticket.event_id)
        .subquery()
    )


class EventRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, event: Event) -> Event:
        self.db.add(event)
        self.db.flush()
        return event

    def get(self, event_id: str) -> Event | None:
        return self.db.get(Event, event_id)

    def lock(self, event_id: str) -> Event | None:
        """Trava a linha do evento até o fim da transação (ponto de serialização de R05/R07, ADR-0002)."""
        return self.db.scalar(
            select(Event)
            .where(Event.id == event_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )

    def occupied_seats(self, event_id: str) -> int:
        return self.db.scalar(
            select(func.count())
            .select_from(Ticket)
            .where(Ticket.event_id == event_id, Ticket.status.in_(OCCUPYING_STATUSES))
        )

    def list_by_organizer_with_occupied(self, organizer_id: str) -> list[tuple[Event, int]]:
        occ = _occupied_subquery()
        rows = self.db.execute(
            select(Event, func.coalesce(occ.c.occupied, 0))
            .outerjoin(occ, occ.c.event_id == Event.id)
            .where(Event.organizer_id == organizer_id)
            .order_by(Event.starts_at)
        ).all()
        return [(e, o) for e, o in rows]

    def list_on_sale_with_occupied(self) -> list[tuple[Event, int]]:
        occ = _occupied_subquery()
        rows = self.db.execute(
            select(Event, func.coalesce(occ.c.occupied, 0))
            .outerjoin(occ, occ.c.event_id == Event.id)
            .where(Event.status == EVENT_PUBLISHED)
            .order_by(Event.starts_at)
        ).all()
        return [(e, o) for e, o in rows]
