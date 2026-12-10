import hmac

from fastapi import APIRouter, Depends, Header
from sqlalchemy.orm import Session

from app.api.schemas import PartnerEventOut
from app.config import get_settings
from app.db import get_db
from app.errors import Unauthorized
from app.services.partner_service import PartnerService
from app.timefmt import to_local_iso


def require_partner_key(x_api_key: str | None = Header(default=None)) -> None:
    """Toda rota de /api/partner exige X-Api-Key == PARTNER_API_KEY (comparação em tempo constante)."""
    expected = get_settings().partner_api_key.encode()
    if x_api_key is None or not hmac.compare_digest(x_api_key.encode(), expected):
        raise Unauthorized("unauthorized")


router = APIRouter(prefix="/api/partner", tags=["partner"], dependencies=[Depends(require_partner_key)])


@router.get("/events", response_model=list[PartnerEventOut], response_model_by_alias=True)
def list_events(db: Session = Depends(get_db)):
    return [
        PartnerEventOut(
            id=v.event.id,
            name=v.event.name,
            starts_at=to_local_iso(v.event.starts_at),
            price_cents=v.event.price_cents,
            available_seats=v.available,
        )
        for v in PartnerService(db).list_events()
    ]
