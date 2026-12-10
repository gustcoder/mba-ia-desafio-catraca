from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session

from app.clock import utcnow
from app.errors import Conflict, InvalidRequest, NotFound
from app.ids import new_id
from app.models.event import EVENT_CANCELLED, EVENT_DRAFT, EVENT_PUBLISHED, Event
from app.models.ticket import TICKET_CANCELLED, TICKET_CONFIRMED, TICKET_PENDING, TICKET_REFUNDED
from app.models.user import User
from app.repositories.event_repository import EventRepository
from app.repositories.ticket_repository import TicketRepository
from app.services.seat_rules import available_seats


@dataclass(frozen=True)
class EventView:
    event: Event
    occupied: int

    @property
    def available(self) -> int:
        return available_seats(self.event, self.occupied)


@dataclass(frozen=True)
class EventChanges:
    name: str | None = None
    starts_at: datetime | None = None
    venue: str | None = None
    capacity: int | None = None
    price_cents: int | None = None


def _ensure_future(starts_at: datetime) -> None:
    if starts_at <= utcnow():
        raise InvalidRequest("starts_at_in_past")


class EventService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.events = EventRepository(db)
        self.tickets = TicketRepository(db)

    # --- organizador -------------------------------------------------------------------------
    def create(
        self, organizer: User, name: str, starts_at: datetime, venue: str, capacity: int, price_cents: int
    ):
        _ensure_future(starts_at)  # R01
        event = Event(
            id=new_id("evt"),
            organizer_id=organizer.id,
            name=name.strip(),
            starts_at=starts_at,
            venue=venue.strip(),
            capacity=capacity,
            price_cents=price_cents,
            status=EVENT_DRAFT,  # R02
        )
        self.events.add(event)
        self.db.commit()
        return EventView(event, 0)

    def get_owned(self, organizer: User, event_id: str) -> EventView:
        event = self._owned(organizer, event_id)
        return EventView(event, self.events.occupied_seats(event.id))

    def list_owned(self, organizer: User) -> list[EventView]:
        return [EventView(e, o) for e, o in self.events.list_by_organizer_with_occupied(organizer.id)]

    def update(self, organizer: User, event_id: str, changes: EventChanges) -> EventView:
        self._owned(organizer, event_id)
        event = self.events.lock(event_id)  # ADR-0002: serializa com compras e cancelamento
        if event.status == EVENT_CANCELLED:
            raise Conflict("event_cancelled")  # R11
        _ensure_future(changes.starts_at or event.starts_at)  # R01: também ao editar
        occupied = self.events.occupied_seats(event.id)
        if changes.capacity is not None and changes.capacity < occupied:
            raise Conflict("capacity_below_occupied")  # R03
        for field in ("name", "venue"):
            value = getattr(changes, field)
            if value is not None:
                setattr(event, field, value.strip())
        for field in ("starts_at", "capacity", "price_cents"):
            value = getattr(changes, field)
            if value is not None:
                setattr(event, field, value)  # preço novo vale só para compras futuras (R03)
        self.db.commit()
        return EventView(event, occupied)

    def publish(self, organizer: User, event_id: str) -> EventView:
        self._owned(organizer, event_id)
        event = self.events.lock(event_id)
        if event.status == EVENT_CANCELLED:
            raise Conflict("event_cancelled")
        if event.status == EVENT_PUBLISHED:
            raise Conflict("already_published")
        event.status = EVENT_PUBLISHED
        event.published_at = utcnow()
        self.db.commit()
        return EventView(event, self.events.occupied_seats(event.id))

    def cancel(self, organizer: User, event_id: str) -> EventView:
        """R11: irreversível e imediato; ingressos mudam na mesma transação que o evento."""
        self._owned(organizer, event_id)
        try:
            event = self.events.lock(event_id)  # serializa com compras em andamento (ADR-0002)
            if event.status == EVENT_CANCELLED:
                raise Conflict("event_cancelled")
            if event.status != EVENT_PUBLISHED:
                raise Conflict("event_not_published")
            event.status = EVENT_CANCELLED
            event.cancelled_at = utcnow()
            self.tickets.bulk_transition(event.id, TICKET_CONFIRMED, TICKET_REFUNDED)
            self.tickets.bulk_transition(event.id, TICKET_PENDING, TICKET_CANCELLED)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return EventView(event, 0)

    # --- público -----------------------------------------------------------------------------
    def get_on_sale(self, event_id: str) -> EventView:
        event = self.events.get(event_id)
        if event is None or event.status != EVENT_PUBLISHED:
            raise NotFound("event_not_available")
        return EventView(event, self.events.occupied_seats(event.id))

    def list_on_sale(self) -> list[EventView]:
        """R02: só publicados e não cancelados."""
        return [EventView(e, o) for e, o in self.events.list_on_sale_with_occupied()]

    def _owned(self, organizer: User, event_id: str) -> Event:
        event = self.events.get(event_id)
        if event is None or event.organizer_id != organizer.id:
            raise NotFound("event_not_found")  # R13: não revela eventos de outro organizador
        return event
