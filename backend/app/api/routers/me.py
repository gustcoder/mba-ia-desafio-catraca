from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_participant
from app.api.schemas import HistoryEntryOut, MyTicketOut
from app.db import get_db
from app.models.user import User
from app.services.ticket_service import TicketService
from app.timefmt import to_local_iso

router = APIRouter(prefix="/api/me", tags=["participant"])


@router.get("/tickets", response_model=list[MyTicketOut], response_model_by_alias=True)
def my_tickets(user: User = Depends(require_participant), db: Session = Depends(get_db)):
    return [
        MyTicketOut(
            ticket_id=i.ticket.id,
            code=i.ticket.code,
            status=i.ticket.status,
            checked_in=i.ticket.checked_in,
            event_id=i.event.id,
            event_name=i.event.name,
            starts_at=to_local_iso(i.event.starts_at),
            price_cents=i.ticket.price_cents,
            card_last4=i.card_last4,
            history=[
                HistoryEntryOut(type=h.type, at=to_local_iso(h.at) if h.at else None) for h in i.history
            ],
        )
        for i in TicketService(db).list_mine(user)
    ]
