"""F07: painel do evento (R12) — conferido contra o estado dos ingressos."""

from collections.abc import Iterator
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.clock import utcnow
from app.config import get_settings
from app.db import SessionLocal
from app.main import app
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


def partner_buy(partner: TestClient, event_id: str, email: str) -> dict:
    r = partner.post(
        f"/api/partner/events/{event_id}/purchases", json={"buyerEmail": email, "cardNumber": CARD_OK}
    )
    assert r.status_code == 202, r.text
    return r.json()


def dashboard(org: TestClient, event_id: str) -> dict:
    r = org.get(f"/api/organizer/events/{event_id}/dashboard")
    assert r.status_code == 200, r.text
    return r.json()


def test_flow_scenario_revenue_uses_price_of_each_purchase(
    org_a: TestClient, participant: TestClient, partner: TestClient
) -> None:
    """Passos 5–10 do fluxo de aceite: 2 × R$ 100,00 + 1 × R$ 150,00 = R$ 350,00."""
    ev = create_event(org_a, capacity=2, priceCents=10000)
    publish(org_a, ev["id"])
    c1 = participant.post(f"/api/events/{ev['id']}/purchases", json={"cardNumber": CARD_OK}).json()["code"]
    process()
    partner_buy(partner, ev["id"], "t2@example.com")  # T2: recusado
    process("declined")
    partner_buy(partner, ev["id"], "t3@example.com")  # T3
    process()
    url = f"/api/organizer/events/{ev['id']}"
    assert org_a.patch(url, json={"capacity": 1}).status_code == 409
    assert org_a.patch(url, json={"priceCents": 15000, "capacity": 3}).status_code == 200
    partner_buy(partner, ev["id"], "t4@example.com")  # T4 a R$ 150,00
    process()
    assert dashboard(org_a, ev["id"]) == {
        "confirmed": 3,
        "pending": 0,
        "checkIns": 0,
        "availableSeats": 0,
        "revenueCents": 35000,
        "refunded": 0,
    }
    org_a.post(f"{url}/checkin", json={"code": c1})
    d = dashboard(org_a, ev["id"])
    assert (d["confirmed"], d["checkIns"]) == (3, 1)


def test_pending_counts_and_then_confirms(org_a: TestClient, partner: TestClient) -> None:
    ev = create_event(org_a, capacity=5, priceCents=2000)
    publish(org_a, ev["id"])
    partner_buy(partner, ev["id"], "a@example.com")
    process("approved", 35.0)
    d = dashboard(org_a, ev["id"])
    assert (d["pending"], d["confirmed"], d["revenueCents"], d["availableSeats"]) == (1, 0, 0, 4)
    process("approved", 35.0, at_offset=45.0)
    d = dashboard(org_a, ev["id"])
    assert (d["pending"], d["confirmed"], d["revenueCents"]) == (0, 1, 2000)


def test_cancelled_event_dashboard(org_a: TestClient, partner: TestClient) -> None:
    """Passos 12–14: estorno não é receita; tudo zera e Estornados conta os confirmados."""
    ev = create_event(org_a, capacity=5, priceCents=5000)
    publish(org_a, ev["id"])
    partner_buy(partner, ev["id"], "t5@example.com")  # T5 lento
    process("approved", 35.0)
    partner_buy(partner, ev["id"], "t6@example.com")  # T6
    process("approved", 0.0)
    org_a.post(f"/api/organizer/events/{ev['id']}/cancel")
    process("approved", 35.0, at_offset=45.0)
    assert dashboard(org_a, ev["id"]) == {
        "confirmed": 0,
        "pending": 0,
        "checkIns": 0,
        "availableSeats": 0,
        "revenueCents": 0,
        "refunded": 1,
    }


def test_dashboard_isolation(org_a: TestClient, org_b: TestClient, participant: TestClient, client) -> None:
    ev = create_event(org_a)
    url = f"/api/organizer/events/{ev['id']}/dashboard"
    r = org_b.get(url)
    assert (r.status_code, r.json()) == (404, {"error": "event_not_found"})
    assert participant.get(url).status_code == 403
    assert TestClient(client.app).get(url).status_code == 401
