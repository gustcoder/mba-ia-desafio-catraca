"""F08: histórico da compra em "Meus ingressos"."""

from collections.abc import Iterator
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.clock import utcnow
from app.config import get_settings
from app.db import SessionLocal
from app.main import app
from app.models.charge import Charge
from app.payments.gateway import GatewayDecision
from app.services.payment_processing_service import PaymentProcessingService
from tests.helpers import create_event, publish

CARD_OK = "4000000000000001"


class FixedGateway:
    def __init__(self, outcome: str, delay: float) -> None:
        self.decision = GatewayDecision(outcome, delay)  # type: ignore[arg-type]

    def authorize(self, card_last4: str) -> GatewayDecision:
        return self.decision


def process(outcome: str = "approved", delay: float = 0.0, at_offset: float = 0.0) -> None:
    with SessionLocal() as db:
        PaymentProcessingService(
            db, FixedGateway(outcome, delay), clock=lambda: utcnow() + timedelta(seconds=at_offset)
        ).process()


@pytest.fixture
def partner() -> Iterator[TestClient]:
    with TestClient(app, headers={"X-Api-Key": get_settings().partner_api_key}) as c:
        yield c


def published(org: TestClient, capacity: int = 5) -> dict:
    ev = create_event(org, capacity=capacity)
    publish(org, ev["id"])
    return ev


def buy(client: TestClient, event_id: str, card: str = CARD_OK) -> dict:
    r = client.post(f"/api/events/{event_id}/purchases", json={"cardNumber": card})
    assert r.status_code == 202, r.text
    return r.json()


def mine(client: TestClient, ticket_id: str) -> dict:
    (t,) = [t for t in client.get("/api/me/tickets").json() if t["ticketId"] == ticket_id]
    return t


def types(item: dict) -> list[str]:
    return [h["type"] for h in item["history"]]


def test_approved_and_checked_in(org_a: TestClient, participant: TestClient) -> None:
    ev = published(org_a)
    bought = buy(participant, ev["id"])
    assert types(mine(participant, bought["ticketId"])) == ["purchased", "awaiting_payment"]
    process()
    org_a.post(f"/api/organizer/events/{ev['id']}/checkin", json={"code": bought["code"]})
    item = mine(participant, bought["ticketId"])
    assert item["cardLast4"] == "0001"
    assert types(item) == ["purchased", "payment_approved", "checked_in"]
    ats = [datetime.fromisoformat(h["at"]) for h in item["history"]]
    assert ats == sorted(ats)
    assert all(h["at"].endswith("-03:00") for h in item["history"])
    assert {
        "ticketId",
        "code",
        "status",
        "checkedIn",
        "eventId",
        "eventName",
        "startsAt",
        "priceCents",
    } <= set(item)


def test_declined_explains_card(org_a: TestClient, participant: TestClient) -> None:
    ev = published(org_a)
    bought = buy(participant, ev["id"], "4111111111114567")
    process("declined")
    item = mine(participant, bought["ticketId"])
    assert (item["status"], item["cardLast4"], types(item)) == (
        "declined",
        "4567",
        ["purchased", "payment_declined"],
    )


def test_scheduled_outcome_is_not_anticipated(org_a: TestClient, participant: TestClient) -> None:
    ev = published(org_a)
    bought = buy(participant, ev["id"], "4000000000000003")
    process("approved", 35.0)
    with SessionLocal() as db:
        charge = db.scalar(select(Charge).where(Charge.ticket_id == bought["ticketId"]))
        assert (charge.status, charge.outcome) == ("scheduled", "approved")
    item = mine(participant, bought["ticketId"])
    assert types(item) == ["purchased", "awaiting_payment"]
    assert item["history"][-1]["at"] is None


def test_cancellation_refund_unpaid_and_late_response(org_a: TestClient, participant: TestClient) -> None:
    ev = published(org_a)
    slow = buy(participant, ev["id"], "4000000000000003")
    process("approved", 35.0)
    paid = buy(participant, ev["id"])
    process("approved", 0.0)
    org_a.post(f"/api/organizer/events/{ev['id']}/cancel")
    assert types(mine(participant, paid["ticketId"])) == [
        "purchased",
        "payment_approved",
        "event_cancelled_refunded",
    ]
    assert types(mine(participant, slow["ticketId"])) == ["purchased", "event_cancelled_unpaid"]
    process("approved", 35.0, at_offset=45.0)  # resposta tardia
    item = mine(participant, slow["ticketId"])
    assert item["status"] == "cancelled"
    assert types(item) == ["purchased", "event_cancelled_unpaid", "late_response_ignored"]


def test_isolation_and_partner_contract_unchanged(
    org_a: TestClient, participant: TestClient, client: TestClient, partner: TestClient
) -> None:
    ev = published(org_a)
    buy(participant, ev["id"])
    with TestClient(app) as other:
        other.post(
            "/api/auth/signup",
            json={"name": "Outra", "email": "outro.f08@example.com", "password": "segredo123"},
        )
        assert other.get("/api/me/tickets").json() == []
    assert TestClient(client.app).get("/api/me/tickets").status_code == 401
    assert org_a.get("/api/me/tickets").status_code == 403
    r = partner.post(
        f"/api/partner/events/{ev['id']}/purchases",
        json={"buyerEmail": "p@example.com", "cardNumber": CARD_OK},
    )
    body = partner.get(f"/api/partner/tickets/{r.json()['ticketId']}").json()
    assert "history" not in body and "cardLast4" not in body
