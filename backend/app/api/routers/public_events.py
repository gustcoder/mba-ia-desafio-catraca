from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.schemas import PublicEventOut
from app.db import get_db
from app.services.event_service import EventService
from app.timefmt import to_local_iso

router = APIRouter(prefix="/api/events", tags=["storefront"])


@router.get("", response_model=list[PublicEventOut], response_model_by_alias=True)
def list_on_sale(db: Session = Depends(get_db)):
    return [
        PublicEventOut(
            id=v.event.id,
            name=v.event.name,
            starts_at=to_local_iso(v.event.starts_at),
            venue=v.event.venue,
            price_cents=v.event.price_cents,
            available_seats=v.available,
        )
        for v in EventService(db).list_on_sale()
    ]
