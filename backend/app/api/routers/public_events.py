from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import require_participant
from app.api.schemas import PublicEventOut, PurchaseOut, StorefrontPurchaseIn
from app.db import get_db
from app.models.ticket import CHANNEL_STOREFRONT
from app.models.user import User
from app.services.event_service import EventService, EventView
from app.services.purchase_service import PurchaseService
from app.timefmt import to_local_iso

router = APIRouter(prefix="/api/events", tags=["storefront"])


def to_public(v: EventView) -> PublicEventOut:
    return PublicEventOut(
        id=v.event.id,
        name=v.event.name,
        starts_at=to_local_iso(v.event.starts_at),
        venue=v.event.venue,
        price_cents=v.event.price_cents,
        available_seats=v.available,
    )


@router.get("", response_model=list[PublicEventOut], response_model_by_alias=True)
def list_on_sale(db: Session = Depends(get_db)):
    return [to_public(v) for v in EventService(db).list_on_sale()]


@router.get("/{event_id}", response_model=PublicEventOut, response_model_by_alias=True)
def get_on_sale(event_id: str, db: Session = Depends(get_db)):
    return to_public(EventService(db).get_on_sale(event_id))


@router.post(
    "/{event_id}/purchases",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=PurchaseOut,
    response_model_by_alias=True,
)
def purchase(
    event_id: str,
    body: StorefrontPurchaseIn,
    user: User = Depends(require_participant),
    db: Session = Depends(get_db),
):
    result = PurchaseService(db).purchase(
        event_id,
        buyer_email=user.email,
        card_number=body.card_number,
        channel=CHANNEL_STOREFRONT,
        user_id=user.id,
    )
    t = result.ticket
    return PurchaseOut(ticket_id=t.id, code=t.code, status=t.status)
