"""Processamento da fila de cobranças chamando o serviço direto (GATEWAY_DELAY_SCALE=0.01 nos gates)."""

import time
from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select, text

from app.db import SessionLocal, engine
from app.models.charge import Charge
from app.models.ticket import Ticket
from app.payments.gateway import GatewayDecision, SimulatedGateway
from app.repositories.charge_repository import ChargeRepository
from app.repositories.ticket_repository import TicketRepository
from app.services.payment_processing_service import PaymentProcessingService
from tests.helpers import create_event, publish


class FixedGateway:
    def __init__(self, outcome: str = "approved", delay: float = 3.0) -> None:
        self.decision = GatewayDecision(outcome, delay)  # type: ignore[arg-type]

    def authorize(self, card_last4: str) -> GatewayDecision:
        return self.decision


def published_event(org: TestClient, capacity: int = 2) -> dict:
    ev = create_event(org, capacity=capacity)
    publish(org, ev["id"])
    return ev


def buy(client: TestClient, event_id: str, card: str) -> str:
    r = client.post(f"/api/events/{event_id}/purchases", json={"cardNumber": card})
    assert r.status_code == 202, r.text
    assert r.json()["status"] == "pending"
    return r.json()["ticketId"]


def charge_of(ticket_id: str) -> Charge:
    with SessionLocal() as db:
        return ChargeRepository(db).get_by_ticket(ticket_id)


def ticket_status(ticket_id: str) -> str:
    with SessionLocal() as db:
        return db.get(Ticket, ticket_id).status


def run_worker_until_done(ticket_id: str, timeout: float = 3.0) -> Charge:
    """Faz o papel do worker: voltas do serviço (cada uma com sessão nova) até a cobrança ser resolvida."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        with SessionLocal() as db:
            PaymentProcessingService(db, SimulatedGateway()).process()
        charge = charge_of(ticket_id)
        if charge.status in ("applied", "ignored"):
            return charge
        time.sleep(0.02)
    raise AssertionError(f"cobrança de {ticket_id} não foi resolvida em {timeout} s")


def test_card_0001_confirms(org_a: TestClient, participant: TestClient) -> None:
    ev = published_event(org_a)
    ticket_id = buy(participant, ev["id"], "4000000000000001")
    charge = run_worker_until_done(ticket_id)
    assert (charge.status, charge.outcome) == ("applied", "approved")
    assert charge.processed_at is not None and charge.processed_at >= charge.respond_at
    assert timedelta(seconds=0.02) <= charge.respond_at - charge.created_at <= timedelta(seconds=0.045)
    assert ticket_status(ticket_id) == "confirmed"
    mine = participant.get("/api/me/tickets").json()
    assert [t["status"] for t in mine if t["ticketId"] == ticket_id] == ["confirmed"]


def test_card_0002_declines_and_frees_seat(org_a: TestClient, participant: TestClient) -> None:
    ev = published_event(org_a, capacity=1)
    ticket_id = buy(participant, ev["id"], "4000000000000002")
    assert participant.get(f"/api/events/{ev['id']}").json()["availableSeats"] == 0
    charge = run_worker_until_done(ticket_id)
    assert (charge.status, charge.outcome) == ("applied", "declined")
    assert ticket_status(ticket_id) == "declined"
    assert participant.get(f"/api/events/{ev['id']}").json()["availableSeats"] == 1
    # A vaga liberada pode ser comprada de novo.
    buy(participant, ev["id"], "4000000000000001")


def test_other_ending_declines(org_a: TestClient, participant: TestClient) -> None:
    ev = published_event(org_a)
    ticket_id = buy(participant, ev["id"], "4000000000000009")
    charge = run_worker_until_done(ticket_id)
    assert (charge.status, charge.outcome) == ("applied", "declined")
    assert ticket_status(ticket_id) == "declined"


def test_slow_cards_follow_table(org_a: TestClient, participant: TestClient) -> None:
    ev = published_event(org_a, capacity=3)
    approved = buy(participant, ev["id"], "4000000000000003")
    declined = buy(participant, ev["id"], "4000000000000004")
    for ticket_id, outcome, final in [
        (approved, "approved", "confirmed"),
        (declined, "declined", "declined"),
    ]:
        charge = run_worker_until_done(ticket_id)
        assert (charge.status, charge.outcome) == ("applied", outcome)
        assert timedelta(seconds=0.3) <= charge.respond_at - charge.created_at <= timedelta(seconds=0.4)
        assert ticket_status(ticket_id) == final
    assert participant.get(f"/api/events/{ev['id']}").json()["availableSeats"] == 2


def test_response_waits_for_respond_at(org_a: TestClient, participant: TestClient) -> None:
    ev = published_event(org_a)
    ticket_id = buy(participant, ev["id"], "4000000000000001")
    with SessionLocal() as db:
        [scheduled] = PaymentProcessingService(db, FixedGateway("approved", 3.0)).schedule_queued()
    created_at = charge_of(ticket_id).created_at
    assert scheduled.respond_at == created_at + timedelta(seconds=3)
    assert charge_of(ticket_id).status == "scheduled"

    with SessionLocal() as db:
        early = PaymentProcessingService(
            db, FixedGateway(), clock=lambda: created_at + timedelta(seconds=2.9)
        )
        assert early.apply_due() == []
    assert ticket_status(ticket_id) == "pending"

    with SessionLocal() as db:
        due = PaymentProcessingService(db, FixedGateway(), clock=lambda: created_at + timedelta(seconds=3.1))
        [result] = due.apply_due()
    assert (result.ticket_id, result.status) == (ticket_id, "applied")
    assert ticket_status(ticket_id) == "confirmed"


def test_late_response_does_not_touch_cancelled_ticket(org_a: TestClient, participant: TestClient) -> None:
    ev = published_event(org_a)
    ticket_id = buy(participant, ev["id"], "4000000000000003")
    with SessionLocal() as db:
        PaymentProcessingService(db, SimulatedGateway()).schedule_queued()
    with engine.begin() as conn:
        conn.execute(text("update tickets set status='cancelled' where id=:id"), {"id": ticket_id})
    charge = run_worker_until_done(ticket_id)
    assert (charge.status, charge.outcome) == ("ignored", "approved")
    assert charge.processed_at is not None
    assert ticket_status(ticket_id) == "cancelled"


def test_transition_only_from_pending(org_a: TestClient, participant: TestClient) -> None:
    ev = published_event(org_a)
    ticket_id = buy(participant, ev["id"], "4000000000000001")
    with SessionLocal() as db:
        repo = TicketRepository(db)
        assert repo.transition_if_pending(ticket_id, "confirmed") is True
        assert repo.transition_if_pending(ticket_id, "declined") is False
        db.commit()
    assert ticket_status(ticket_id) == "confirmed"


def test_charges_survive_worker_restart(org_a: TestClient, participant: TestClient) -> None:
    ev = published_event(org_a, capacity=3)
    scheduled_before = buy(participant, ev["id"], "4000000000000001")
    with SessionLocal() as db:
        PaymentProcessingService(db, SimulatedGateway()).schedule_queued()
    # "Restart": o worker antigo some com a cobrança só agendada; outra compra chega com ele fora do ar.
    queued_while_down = buy(participant, ev["id"], "4000000000000002")
    assert charge_of(scheduled_before).status == "scheduled"
    assert charge_of(queued_while_down).status == "queued"

    assert run_worker_until_done(scheduled_before).status == "applied"
    assert run_worker_until_done(queued_while_down).status == "applied"
    assert ticket_status(scheduled_before) == "confirmed"
    assert ticket_status(queued_while_down) == "declined"


def test_locked_charges_are_skipped(org_a: TestClient, participant: TestClient) -> None:
    ev = published_event(org_a)
    ticket_id = buy(participant, ev["id"], "4000000000000001")
    with SessionLocal() as first, SessionLocal() as second:
        assert [c.ticket_id for c in ChargeRepository(first).lock_queued(10)] == [ticket_id]
        # Outro worker não espera o lock nem pega a mesma cobrança.
        assert ChargeRepository(second).lock_queued(10) == []
        first.rollback()
        assert [c.ticket_id for c in ChargeRepository(second).lock_queued(10)] == [ticket_id]
        second.rollback()


def test_queue_is_empty_after_processing(org_a: TestClient, participant: TestClient) -> None:
    ev = published_event(org_a)
    ticket_id = buy(participant, ev["id"], "4000000000000001")
    run_worker_until_done(ticket_id)
    with SessionLocal() as db:
        service = PaymentProcessingService(db, SimulatedGateway())
        assert service.process() == ([], [])
        pending = db.scalars(select(Charge).where(Charge.status.in_(["queued", "scheduled"]))).all()
        assert pending == []
