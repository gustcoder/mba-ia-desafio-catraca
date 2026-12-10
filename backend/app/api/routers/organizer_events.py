from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import require_organizer
from app.api.schemas import (
    CheckinIn,
    CheckinOut,
    DashboardOut,
    EventCreateIn,
    EventUpdateIn,
    OrganizerEventOut,
)
from app.db import get_db
from app.models.user import User
from app.services.event_service import EventChanges, EventService, EventView
from app.services.operations_service import OperationsService
from app.timefmt import to_local_iso

router = APIRouter(prefix="/api/organizer/events", tags=["organizer"])


def to_out(view: EventView) -> OrganizerEventOut:
    e = view.event
    return OrganizerEventOut(
        id=e.id,
        name=e.name,
        starts_at=to_local_iso(e.starts_at),
        venue=e.venue,
        capacity=e.capacity,
        price_cents=e.price_cents,
        status=e.status,
        occupied_seats=view.occupied,
        available_seats=view.available,
    )


@router.get("", response_model=list[OrganizerEventOut], response_model_by_alias=True)
def list_events(user: User = Depends(require_organizer), db: Session = Depends(get_db)):
    return [to_out(v) for v in EventService(db).list_owned(user)]


@router.post(
    "", status_code=status.HTTP_201_CREATED, response_model=OrganizerEventOut, response_model_by_alias=True
)
def create_event(body: EventCreateIn, user: User = Depends(require_organizer), db: Session = Depends(get_db)):
    view = EventService(db).create(
        user, body.name, body.starts_at, body.venue, body.capacity, body.price_cents
    )
    return to_out(view)


@router.get("/{event_id}", response_model=OrganizerEventOut, response_model_by_alias=True)
def get_event(event_id: str, user: User = Depends(require_organizer), db: Session = Depends(get_db)):
    return to_out(EventService(db).get_owned(user, event_id))


@router.patch("/{event_id}", response_model=OrganizerEventOut, response_model_by_alias=True)
def update_event(
    event_id: str, body: EventUpdateIn, user: User = Depends(require_organizer), db: Session = Depends(get_db)
):
    changes = EventChanges(
        name=body.name,
        starts_at=body.starts_at,
        venue=body.venue,
        capacity=body.capacity,
        price_cents=body.price_cents,
    )
    return to_out(EventService(db).update(user, event_id, changes))


@router.post("/{event_id}/publish", response_model=OrganizerEventOut, response_model_by_alias=True)
def publish_event(event_id: str, user: User = Depends(require_organizer), db: Session = Depends(get_db)):
    return to_out(EventService(db).publish(user, event_id))


@router.post("/{event_id}/cancel", response_model=OrganizerEventOut, response_model_by_alias=True)
def cancel_event(event_id: str, user: User = Depends(require_organizer), db: Session = Depends(get_db)):
    return to_out(EventService(db).cancel(user, event_id))


@router.post("/{event_id}/checkin", response_model=CheckinOut, response_model_by_alias=True)
def check_in(
    event_id: str, body: CheckinIn, user: User = Depends(require_organizer), db: Session = Depends(get_db)
):
    result = OperationsService(db).check_in(user, event_id, body.code)
    return CheckinOut(result=result.result, message=result.message)


@router.get("/{event_id}/dashboard", response_model=DashboardOut, response_model_by_alias=True)
def dashboard(event_id: str, user: User = Depends(require_organizer), db: Session = Depends(get_db)):
    d = OperationsService(db).dashboard(user, event_id)
    return DashboardOut(
        confirmed=d.confirmed,
        pending=d.pending,
        check_ins=d.check_ins,
        available_seats=d.available_seats,
        revenue_cents=d.revenue_cents,
        refunded=d.refunded,
    )
