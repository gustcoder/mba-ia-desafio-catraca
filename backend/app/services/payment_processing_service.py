"""Processamento da fila de cobranças (ADR-0003, R06, R08, R11).

Duas etapas, cada uma numa transação curta com `FOR UPDATE SKIP LOCKED`:
1. `schedule_queued`: consulta o gateway e agenda a resposta em `created_at + atraso`;
2. `apply_due`: aplica as respostas vencidas, só a ingressos ainda pendentes.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.clock import utcnow
from app.models.charge import CHARGE_APPLIED, CHARGE_IGNORED, CHARGE_SCHEDULED, OUTCOME_APPROVED
from app.models.ticket import TICKET_CONFIRMED, TICKET_DECLINED
from app.payments.gateway import PaymentGateway
from app.repositories.charge_repository import ChargeRepository
from app.repositories.ticket_repository import TicketRepository

BATCH_LIMIT = 100


@dataclass(frozen=True)
class ScheduledCharge:
    charge_id: str
    ticket_id: str
    outcome: str
    respond_at: datetime


@dataclass(frozen=True)
class AppliedCharge:
    charge_id: str
    ticket_id: str
    outcome: str
    status: str  # applied | ignored


class PaymentProcessingService:
    def __init__(self, db: Session, gateway: PaymentGateway, clock: Callable[[], datetime] = utcnow) -> None:
        self.db = db
        self.gateway = gateway
        self.clock = clock
        self.charges = ChargeRepository(db)
        self.tickets = TicketRepository(db)

    def schedule_queued(self, limit: int = BATCH_LIMIT) -> list[ScheduledCharge]:
        try:
            scheduled = []
            for charge in self.charges.lock_queued(limit):
                decision = self.gateway.authorize(charge.card_last4)
                # Atraso contado a partir da compra: um worker atrasado ou reiniciado não estica a resposta.
                charge.outcome = decision.outcome
                charge.respond_at = charge.created_at + timedelta(seconds=decision.delay_seconds)
                charge.status = CHARGE_SCHEDULED
                scheduled.append(
                    ScheduledCharge(charge.id, charge.ticket_id, charge.outcome, charge.respond_at)
                )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return scheduled

    def apply_due(self, limit: int = BATCH_LIMIT) -> list[AppliedCharge]:
        try:
            now = self.clock()
            applied = []
            for charge in self.charges.lock_due(now, limit):
                new_status = TICKET_CONFIRMED if charge.outcome == OUTCOME_APPROVED else TICKET_DECLINED
                # Transição condicional: ingresso cancelado/estornado antes da resposta não muda (R11).
                changed = self.tickets.transition_if_pending(charge.ticket_id, new_status)
                charge.status = CHARGE_APPLIED if changed else CHARGE_IGNORED
                charge.processed_at = now
                applied.append(AppliedCharge(charge.id, charge.ticket_id, charge.outcome, charge.status))
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return applied

    def process(self, limit: int = BATCH_LIMIT) -> tuple[list[ScheduledCharge], list[AppliedCharge]]:
        """Uma volta do worker: agenda as novas e aplica as vencidas."""
        return self.schedule_queued(limit), self.apply_due(limit)
