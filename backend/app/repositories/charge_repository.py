from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.charge import CHARGE_QUEUED, CHARGE_SCHEDULED, Charge


class ChargeRepository:
    """Fila de cobranças do gateway (ADR-0003). As leituras da fila travam as linhas com SKIP LOCKED."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, charge: Charge) -> Charge:
        self.db.add(charge)
        self.db.flush()
        return charge

    def get_by_ticket(self, ticket_id: str) -> Charge | None:
        return self.db.scalar(select(Charge).where(Charge.ticket_id == ticket_id))

    def lock_queued(self, limit: int) -> list[Charge]:
        return list(
            self.db.scalars(
                select(Charge)
                .where(Charge.status == CHARGE_QUEUED)
                .order_by(Charge.created_at)
                .limit(limit)
                .with_for_update(skip_locked=True)
            )
        )

    def lock_due(self, now: datetime, limit: int) -> list[Charge]:
        return list(
            self.db.scalars(
                select(Charge)
                .where(Charge.status == CHARGE_SCHEDULED, Charge.respond_at <= now)
                .order_by(Charge.respond_at)
                .limit(limit)
                .with_for_update(skip_locked=True)
            )
        )
