import hmac

from fastapi import APIRouter, Depends, Header, Request, status
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.api.schemas import PartnerEventOut, PartnerPurchaseIn, PartnerTicketOut, PurchaseOut
from app.config import get_settings
from app.db import get_db
from app.errors import InvalidRequest, Unauthorized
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


async def _read_purchase_body(request: Request) -> PartnerPurchaseIn:
    # Corpo lido manualmente: qualquer falha vira 422 depois da chave e antes de olhar o evento.
    try:
        return PartnerPurchaseIn.model_validate(await request.json())
    except (ValueError, ValidationError) as exc:
        raise InvalidRequest("invalid_request") from exc


@router.post(
    "/events/{event_id}/purchases",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=PurchaseOut,
    response_model_by_alias=True,
)
def purchase(
    event_id: str,
    body: PartnerPurchaseIn = Depends(_read_purchase_body),
    db: Session = Depends(get_db),
):
    t = PartnerService(db).purchase(event_id, body.buyer_email, body.card_number).ticket
    return PurchaseOut(ticket_id=t.id, code=t.code, status=t.status)


@router.get("/tickets/{ticket_id}", response_model=PartnerTicketOut, response_model_by_alias=True)
def get_ticket(ticket_id: str, db: Session = Depends(get_db)):
    t = PartnerService(db).get_ticket(ticket_id)
    return PartnerTicketOut(
        ticket_id=t.id, code=t.code, event_id=t.event_id, status=t.status, checked_in=t.checked_in
    )
