import re
import threading

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.db import SessionLocal
from app.errors import Conflict
from app.models.charge import Charge
from app.models.ticket import Ticket
from app.services.purchase_service import PurchaseService
from tests.helpers import create_event, publish

CARD_OK = "4000000000000001"
CODE_RE = re.compile(r"^[A-HJ-NP-Z2-9]{8}$")


def published_event(org: TestClient, **kw) -> dict:
    ev = create_event(org, **kw)
    publish(org, ev["id"])
    return ev


def buy(client: TestClient, event_id: str, card: str = CARD_OK):
    return client.post(f"/api/events/{event_id}/purchases", json={"cardNumber": card})


def count_tickets(event_id: str) -> int:
    with SessionLocal() as db:
        return db.scalar(select(func.count()).select_from(Ticket).where(Ticket.event_id == event_id))


def test_storefront_lists_and_shows_published_only(org_a: TestClient, client: TestClient) -> None:
    draft = create_event(org_a, name="Rascunho")
    anon = TestClient(client.app)
    r = anon.get(f"/api/events/{draft['id']}")
    assert (r.status_code, r.json()) == (404, {"error": "event_not_available"})
    publish(org_a, draft["id"])
    r = anon.get(f"/api/events/{draft['id']}")
    assert r.status_code == 200 and r.json()["availableSeats"] == 2


def test_purchase_starts_pending_and_occupies_seat(org_a: TestClient, participant: TestClient) -> None:
    ev = published_event(org_a, capacity=2)
    r = buy(participant, ev["id"])
    assert r.status_code == 202
    body = r.json()
    assert body["status"] == "pending" and body["ticketId"].startswith("tkt_")
    assert CODE_RE.fullmatch(body["code"])
    assert participant.get(f"/api/events/{ev['id']}").json()["availableSeats"] == 1
    with SessionLocal() as db:
        charge = db.scalar(select(Charge).where(Charge.ticket_id == body["ticketId"]))
        assert (charge.status, charge.card_last4) == ("queued", "0001")


@pytest.mark.parametrize("card", ["123", "40000000000000011", "400000000000000a", "", " 4000000000000001"])
def test_invalid_card_creates_nothing(org_a: TestClient, participant: TestClient, card: str) -> None:
    ev = published_event(org_a)
    r = buy(participant, ev["id"], card)
    assert (r.status_code, r.json()) == (422, {"error": "invalid_request"})
    assert count_tickets(ev["id"]) == 0


def test_invalid_card_checked_before_event(participant: TestClient) -> None:
    r = buy(participant, "evt_naoexiste", "123")
    assert (r.status_code, r.json()) == (422, {"error": "invalid_request"})


def test_unavailable_events(org_a: TestClient, participant: TestClient) -> None:
    draft = create_event(org_a)
    for event_id in [draft["id"], "evt_naoexiste"]:
        r = buy(participant, event_id)
        assert (r.status_code, r.json()) == (404, {"error": "event_not_available"})


def test_sold_out(org_a: TestClient, participant: TestClient) -> None:
    ev = published_event(org_a, capacity=1)
    assert buy(participant, ev["id"]).status_code == 202
    r = buy(participant, ev["id"])
    assert (r.status_code, r.json()) == (409, {"error": "sold_out"})
    assert participant.get(f"/api/events/{ev['id']}").json()["availableSeats"] == 0


def test_price_snapshot(org_a: TestClient, participant: TestClient) -> None:
    ev = published_event(org_a, capacity=3, priceCents=10000)
    first = buy(participant, ev["id"]).json()["ticketId"]
    assert org_a.patch(f"/api/organizer/events/{ev['id']}", json={"priceCents": 15000}).status_code == 200
    second = buy(participant, ev["id"]).json()["ticketId"]
    with SessionLocal() as db:
        assert db.get(Ticket, first).price_cents == 10000
        assert db.get(Ticket, second).price_cents == 15000


def test_capacity_vs_storefront_pending(org_a: TestClient, participant: TestClient) -> None:
    ev = published_event(org_a, capacity=3)
    buy(participant, ev["id"])
    buy(participant, ev["id"])
    url = f"/api/organizer/events/{ev['id']}"
    r = org_a.patch(url, json={"capacity": 1})
    assert (r.status_code, r.json()) == (409, {"error": "capacity_below_occupied"})
    assert org_a.patch(url, json={"capacity": 4}).status_code == 200


def test_my_tickets_only_own(org_a: TestClient, participant: TestClient, client: TestClient) -> None:
    ev = published_event(org_a, capacity=5)
    other = TestClient(client.app)
    other.post("/api/auth/signup", json={"name": "Nova", "email": "nova@example.com", "password": "segredo1"})
    mine = buy(other, ev["id"]).json()
    tickets = other.get("/api/me/tickets").json()
    assert [(t["ticketId"], t["code"], t["status"], t["eventName"]) for t in tickets] == [
        (mine["ticketId"], mine["code"], "pending", ev["name"])
    ]
    assert participant.get("/api/me/tickets").json() == []


def test_guards(org_a: TestClient, client: TestClient) -> None:
    ev = published_event(org_a)
    anon = TestClient(client.app)
    assert buy(anon, ev["id"]).status_code == 401
    assert buy(org_a, ev["id"]).status_code == 403
    assert anon.get("/api/me/tickets").status_code == 401


@pytest.mark.parametrize("round_", range(3))
def test_concurrent_purchases_never_oversell(org_a: TestClient, round_: int) -> None:
    """R07: 30 compras simultâneas em evento de lotação 5 → exatamente 5 sucessos e 25 sold_out."""
    ev = published_event(org_a, capacity=5, name=f"Rajada {round_}")
    barrier = threading.Barrier(30)
    outcomes: list[str] = []
    lock = threading.Lock()

    def attempt(i: int) -> None:
        with SessionLocal() as db:
            barrier.wait()
            try:
                PurchaseService(db).purchase(ev["id"], f"carga{i}@example.com", CARD_OK, "partner")
                result = "ok"
            except Conflict as exc:
                result = exc.code
        with lock:
            outcomes.append(result)

    threads = [threading.Thread(target=attempt, args=(i,)) for i in range(30)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30)
    assert outcomes.count("ok") == 5
    assert outcomes.count("sold_out") == 25
    assert count_tickets(ev["id"]) == 5
