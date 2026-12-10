"""F07: check-in (R10) — mensagens exatas, na ordem."""

import threading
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


def published(org: TestClient, **kw) -> dict:
    ev = create_event(org, **kw)
    publish(org, ev["id"])
    return ev


def buy(client: TestClient, event_id: str, card: str = CARD_OK) -> dict:
    r = client.post(f"/api/events/{event_id}/purchases", json={"cardNumber": card})
    assert r.status_code == 202, r.text
    return r.json()


def check_in(org: TestClient, event_id: str, code: str):
    return org.post(f"/api/organizer/events/{event_id}/checkin", json={"code": code})


def message(org: TestClient, event_id: str, code: str) -> str:
    r = check_in(org, event_id, code)
    assert r.status_code == 200, r.text
    return r.json()["message"]


def test_admitted_then_already_used(org_a: TestClient, participant: TestClient) -> None:
    ev = published(org_a, capacity=3)
    c1 = buy(participant, ev["id"])["code"]
    process()
    r = check_in(org_a, ev["id"], c1)
    assert r.json() == {"result": "admitted", "message": "Entrada liberada"}
    assert message(org_a, ev["id"], c1) == "Ingresso já utilizado"
    assert message(org_a, ev["id"], f"  {c1.lower()}  ") == "Ingresso já utilizado"


def test_not_confirmed(org_a: TestClient, participant: TestClient) -> None:
    ev = published(org_a, capacity=3)
    pending = buy(participant, ev["id"], "4000000000000003")["code"]
    process("approved", 35.0)  # agendado, ainda pendente
    declined = buy(participant, ev["id"], "4000000000000002")["code"]
    process("declined", 0.0)
    assert message(org_a, ev["id"], pending) == "Ingresso não confirmado"
    assert message(org_a, ev["id"], declined) == "Ingresso não confirmado"


def test_invalid_code_or_other_event(org_a: TestClient, org_b: TestClient, partner: TestClient) -> None:
    ev = published(org_a, capacity=2)
    other = published(org_b, capacity=1)
    c3 = partner.post(
        f"/api/partner/events/{other['id']}/purchases",
        json={"buyerEmail": "c3@example.com", "cardNumber": CARD_OK},
    ).json()["code"]
    process()
    assert message(org_a, ev["id"], "ZZZZZZZZ") == "Ingresso inválido para este evento"
    assert message(org_a, ev["id"], "") == "Ingresso inválido para este evento"
    assert message(org_a, ev["id"], c3) == "Ingresso inválido para este evento"


def test_cancelled_event_comes_before_ticket_status(org_a: TestClient, participant: TestClient) -> None:
    ev = published(org_a, capacity=3)
    confirmed = buy(participant, ev["id"])["code"]
    process()
    pending = buy(participant, ev["id"], "4000000000000003")["code"]
    process("approved", 35.0)
    org_a.post(f"/api/organizer/events/{ev['id']}/cancel")
    process("approved", 35.0, at_offset=45.0)  # resposta tardia ignorada
    assert message(org_a, ev["id"], confirmed) == "Evento cancelado"
    assert message(org_a, ev["id"], pending) == "Evento cancelado"
    assert message(org_a, ev["id"], "ZZZZZZZZ") == "Ingresso inválido para este evento"


def test_partner_tickets_check_in(org_a: TestClient, partner: TestClient) -> None:
    ev = published(org_a, capacity=2)
    body = partner.post(
        f"/api/partner/events/{ev['id']}/purchases",
        json={"buyerEmail": "t@example.com", "cardNumber": CARD_OK},
    ).json()
    process()
    assert message(org_a, ev["id"], body["code"]) == "Entrada liberada"
    assert partner.get(f"/api/partner/tickets/{body['ticketId']}").json()["checkedIn"] is True


def test_concurrent_double_check_in(org_a: TestClient, participant: TestClient) -> None:
    ev = published(org_a, capacity=2)
    code = buy(participant, ev["id"])["code"]
    process()
    barrier = threading.Barrier(2)
    messages: list[str] = []

    def validate() -> None:
        with TestClient(app) as c:
            c.post("/api/auth/login", json={"email": "org.a@catraca.test", "password": "catraca123"})
            barrier.wait()
            messages.append(message(c, ev["id"], code))

    threads = [threading.Thread(target=validate) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=15)
    assert sorted(messages) == ["Entrada liberada", "Ingresso já utilizado"]


def test_check_in_isolation(org_a: TestClient, org_b: TestClient, participant: TestClient, client) -> None:
    ev = published(org_a, capacity=2)
    code = buy(participant, ev["id"])["code"]
    process()
    r = check_in(org_b, ev["id"], code)
    assert (r.status_code, r.json()) == (404, {"error": "event_not_found"})
    assert check_in(participant, ev["id"], code).status_code == 403
    assert check_in(TestClient(client.app), ev["id"], code).status_code == 401
    assert message(org_a, ev["id"], code) == "Entrada liberada"  # nada foi consumido pelas tentativas
