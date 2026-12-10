"""F06: cancelamento (R11) e seu encontro com vitrine, API de parceiros e gateway."""

import threading
from collections.abc import Iterator
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.clock import utcnow
from app.config import get_settings
from app.db import SessionLocal
from app.errors import DomainError
from app.main import app
from app.models.charge import Charge
from app.models.ticket import Ticket
from app.payments.gateway import GatewayDecision
from app.services.payment_processing_service import PaymentProcessingService
from app.services.purchase_service import PurchaseService
from tests.helpers import create_event, publish

CARD_OK = "4000000000000001"


class FixedGateway:
    def __init__(self, outcome: str, delay: float) -> None:
        self.decision = GatewayDecision(outcome, delay)  # type: ignore[arg-type]

    def authorize(self, card_last4: str) -> GatewayDecision:
        return self.decision


@pytest.fixture
def partner() -> Iterator[TestClient]:
    with TestClient(app, headers={"X-Api-Key": get_settings().partner_api_key}) as c:
        yield c


def published(org: TestClient, capacity: int = 5) -> dict:
    ev = create_event(org, capacity=capacity, priceCents=5000)
    publish(org, ev["id"])
    return ev


def buy(client: TestClient, event_id: str, card: str = CARD_OK) -> str:
    r = client.post(f"/api/events/{event_id}/purchases", json={"cardNumber": card})
    assert r.status_code == 202, r.text
    return r.json()["ticketId"]


def process(outcome: str, delay: float, at_offset: float = 0.0) -> None:
    """Uma volta do worker com um gateway fixo e um relógio deslocado (sem dormir)."""
    with SessionLocal() as db:
        PaymentProcessingService(
            db, FixedGateway(outcome, delay), clock=lambda: utcnow() + timedelta(seconds=at_offset)
        ).process()


def status_of(ticket_id: str) -> str:
    with SessionLocal() as db:
        return db.get(Ticket, ticket_id).status


def cancel(org: TestClient, event_id: str):
    return org.post(f"/api/organizer/events/{event_id}/cancel")


def test_cancel_published_event(org_a: TestClient) -> None:
    ev = published(org_a)
    r = cancel(org_a, ev["id"])
    assert r.status_code == 200
    assert (r.json()["status"], r.json()["availableSeats"]) == ("cancelled", 0)


def test_only_published_can_be_cancelled(org_a: TestClient, org_b: TestClient) -> None:
    draft = create_event(org_a)
    r = cancel(org_a, draft["id"])
    assert (r.status_code, r.json()) == (409, {"error": "event_not_published"})
    ev = published(org_a)
    r = cancel(org_b, ev["id"])
    assert (r.status_code, r.json()) == (404, {"error": "event_not_found"})
    assert cancel(org_a, ev["id"]).status_code == 200
    r = cancel(org_a, ev["id"])
    assert (r.status_code, r.json()) == (409, {"error": "event_cancelled"})


def test_cancelled_event_cannot_be_edited_or_republished(org_a: TestClient) -> None:
    ev = published(org_a)
    cancel(org_a, ev["id"])
    url = f"/api/organizer/events/{ev['id']}"
    for r in [org_a.patch(url, json={"name": "Outro"}), org_a.post(f"{url}/publish")]:
        assert (r.status_code, r.json()) == (409, {"error": "event_cancelled"})
    assert org_a.get(url).json()["name"] == ev["name"]


def test_ticket_transitions(org_a: TestClient, participant: TestClient) -> None:
    ev = published(org_a)
    confirmed = buy(participant, ev["id"])
    process("approved", 0.0)
    declined = buy(participant, ev["id"])
    process("declined", 0.0)
    pending = buy(participant, ev["id"])
    assert [status_of(t) for t in (confirmed, declined, pending)] == ["confirmed", "declined", "pending"]
    cancel(org_a, ev["id"])
    assert [status_of(t) for t in (confirmed, declined, pending)] == ["refunded", "declined", "cancelled"]
    mine = {t["ticketId"]: t["status"] for t in participant.get("/api/me/tickets").json()}
    assert mine[confirmed] == "refunded" and mine[pending] == "cancelled"


def test_late_gateway_response_is_ignored(org_a: TestClient, participant: TestClient) -> None:
    """X-D09: cartão lento aprovado depois do cancelamento não muda o ingresso cancelado."""
    ev = published(org_a)
    ticket = buy(participant, ev["id"], "4000000000000003")
    process("approved", 35.0)  # agenda a resposta para daqui a 35 s
    assert status_of(ticket) == "pending"
    cancel(org_a, ev["id"])
    process("approved", 35.0, at_offset=45.0)  # 45 s depois: a resposta chega
    assert status_of(ticket) == "cancelled"
    with SessionLocal() as db:
        assert db.scalar(select(Charge.status).where(Charge.ticket_id == ticket)) == "ignored"


def test_cancelled_event_leaves_storefront_and_partner_api(
    org_a: TestClient, participant: TestClient, partner: TestClient
) -> None:
    ev = published(org_a)
    ticket = buy(participant, ev["id"])
    cancel(org_a, ev["id"])
    assert ev["id"] not in [e["id"] for e in participant.get("/api/events").json()]
    assert ev["id"] not in [e["id"] for e in partner.get("/api/partner/events").json()]
    for r in [
        participant.get(f"/api/events/{ev['id']}"),
        participant.post(f"/api/events/{ev['id']}/purchases", json={"cardNumber": CARD_OK}),
        partner.post(
            f"/api/partner/events/{ev['id']}/purchases",
            json={"buyerEmail": "t@example.com", "cardNumber": CARD_OK},
        ),
    ]:
        assert (r.status_code, r.json()) == (404, {"error": "event_not_available"})
    assert partner.get(f"/api/partner/tickets/{ticket}").json()["status"] == "cancelled"


def test_cancel_concurrent_with_purchases(org_a: TestClient) -> None:
    """F06-C05: compras disparadas junto com o cancelamento não deixam ingresso ocupando vaga."""
    ev = published(org_a, capacity=50)
    barrier = threading.Barrier(21)
    results: list[str] = []
    lock = threading.Lock()

    def purchase(i: int) -> None:
        with SessionLocal() as db:
            barrier.wait()
            try:
                PurchaseService(db).purchase(ev["id"], f"c{i}@example.com", CARD_OK, "partner")
                outcome = "ok"
            except DomainError as exc:
                outcome = exc.code
        with lock:
            results.append(outcome)

    def do_cancel() -> None:
        barrier.wait()
        with lock:
            results.append(f"cancel:{cancel(org_a, ev['id']).status_code}")

    threads = [threading.Thread(target=purchase, args=(i,)) for i in range(20)]
    threads.append(threading.Thread(target=do_cancel))
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30)

    assert "cancel:200" in results
    assert set(results) - {"cancel:200"} <= {"ok", "event_not_available"}
    with SessionLocal() as db:
        occupying = db.scalar(
            select(func.count())
            .select_from(Ticket)
            .where(Ticket.event_id == ev["id"], Ticket.status.in_(("pending", "confirmed")))
        )
        cancelled = db.scalar(
            select(func.count())
            .select_from(Ticket)
            .where(Ticket.event_id == ev["id"], Ticket.status == "cancelled")
        )
    assert occupying == 0
    assert cancelled == results.count("ok")
