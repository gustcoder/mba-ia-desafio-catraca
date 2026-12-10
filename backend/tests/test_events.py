import threading
import time

from fastapi.testclient import TestClient
from sqlalchemy import text

from app.db import SessionLocal
from app.repositories.event_repository import EventRepository
from tests.helpers import create_event, future_iso, insert_ticket, past_iso, publish


def test_create_event_starts_as_draft(org_a: TestClient) -> None:
    ev = create_event(org_a)
    assert ev["status"] == "draft"
    assert ev["id"].startswith("evt_")
    assert ev["startsAt"].endswith("-03:00")
    assert (ev["capacity"], ev["priceCents"], ev["availableSeats"]) == (2, 10000, 2)


def test_create_event_validation(org_a: TestClient) -> None:
    base = {"name": "X", "startsAt": future_iso(), "venue": "Y", "capacity": 2, "priceCents": 100}
    for override in [{"capacity": 0}, {"priceCents": 0}, {"priceCents": -5}, {"name": ""}, {"venue": "  "}]:
        r = org_a.post("/api/organizer/events", json={**base, **override})
        assert (r.status_code, r.json()) == (422, {"error": "invalid_request"}), override
    body = dict(base)
    del body["name"]
    assert org_a.post("/api/organizer/events", json=body).status_code == 422
    naive = {**base, "startsAt": "2099-01-01T20:00:00"}
    assert org_a.post("/api/organizer/events", json=naive).status_code == 422


def test_past_start_rejected_on_create_and_edit(org_a: TestClient) -> None:
    r = org_a.post(
        "/api/organizer/events",
        json={"name": "X", "startsAt": past_iso(), "venue": "Y", "capacity": 2, "priceCents": 100},
    )
    assert (r.status_code, r.json()) == (422, {"error": "starts_at_in_past"})
    ev = create_event(org_a)
    r = org_a.patch(f"/api/organizer/events/{ev['id']}", json={"startsAt": past_iso()})
    assert (r.status_code, r.json()) == (422, {"error": "starts_at_in_past"})
    assert org_a.get(f"/api/organizer/events/{ev['id']}").json()["startsAt"] == ev["startsAt"]


def test_publish(org_a: TestClient) -> None:
    ev = create_event(org_a)
    assert publish(org_a, ev["id"])["status"] == "published"
    r = org_a.post(f"/api/organizer/events/{ev['id']}/publish")
    assert (r.status_code, r.json()) == (409, {"error": "already_published"})


def test_on_sale_lists_only_published(org_a: TestClient, client: TestClient) -> None:
    draft = create_event(org_a, name="Rascunho")
    pub = create_event(org_a, name="Publicado", capacity=5)
    publish(org_a, pub["id"])
    insert_ticket(pub["id"], "pending")
    insert_ticket(pub["id"], "declined")
    anon = TestClient(client.app)
    listed = anon.get("/api/events").json()
    ids = [e["id"] for e in listed]
    assert pub["id"] in ids and draft["id"] not in ids
    assert next(e for e in listed if e["id"] == pub["id"])["availableSeats"] == 4


def test_capacity_cannot_go_below_occupied(org_a: TestClient) -> None:
    ev = create_event(org_a, capacity=2)
    insert_ticket(ev["id"], "pending")
    insert_ticket(ev["id"], "confirmed")
    insert_ticket(ev["id"], "declined")
    url = f"/api/organizer/events/{ev['id']}"
    r = org_a.patch(url, json={"capacity": 1})
    assert (r.status_code, r.json()) == (409, {"error": "capacity_below_occupied"})
    assert org_a.patch(url, json={"capacity": 2}).status_code == 200
    r = org_a.patch(url, json={"capacity": 3})
    assert r.status_code == 200
    assert (r.json()["occupiedSeats"], r.json()["availableSeats"]) == (2, 1)


def test_price_change(org_a: TestClient) -> None:
    ev = create_event(org_a)
    r = org_a.patch(f"/api/organizer/events/{ev['id']}", json={"priceCents": 15000})
    assert (r.status_code, r.json()["priceCents"]) == (200, 15000)


def test_organizer_isolation(org_a: TestClient, org_b: TestClient) -> None:
    ev = create_event(org_a)
    assert [e["id"] for e in org_a.get("/api/organizer/events").json()] == [ev["id"]]
    assert org_b.get("/api/organizer/events").json() == []
    url = f"/api/organizer/events/{ev['id']}"
    for r in [org_b.get(url), org_b.patch(url, json={"name": "hack"}), org_b.post(f"{url}/publish")]:
        assert (r.status_code, r.json()) == (404, {"error": "event_not_found"})
    assert org_a.get(url).json()["name"] == ev["name"]


def test_participant_and_visitor_blocked(
    org_a: TestClient, participant: TestClient, client: TestClient
) -> None:
    ev = create_event(org_a)
    url = f"/api/organizer/events/{ev['id']}"
    assert participant.get(url).status_code == 403
    assert TestClient(client.app).get(url).status_code == 401


def test_capacity_edit_waits_for_event_lock(org_a: TestClient) -> None:
    """Com o lock do evento em outra transação, a edição de lotação espera e então vê a ocupação nova."""
    ev = create_event(org_a, capacity=3)
    insert_ticket(ev["id"], "pending")
    result: dict = {}

    def edit() -> None:
        result["response"] = org_a.patch(f"/api/organizer/events/{ev['id']}", json={"capacity": 1})

    with SessionLocal() as holder:
        EventRepository(holder).lock(ev["id"])
        worker = threading.Thread(target=edit)
        worker.start()
        time.sleep(0.5)
        assert worker.is_alive(), "a edição deveria estar esperando o lock"
        insert_ticket_in_session(holder, ev["id"])
        holder.commit()
    worker.join(timeout=10)
    r = result["response"]
    assert (r.status_code, r.json()) == (409, {"error": "capacity_below_occupied"})


def insert_ticket_in_session(db, event_id: str) -> None:
    db.execute(
        text(
            "insert into tickets (id, event_id, status, created_at, code, price_cents, buyer_email, channel)"
            " values ('tkt_lock', :e, 'pending', now(), 'LOCKLOCK', 1000, 'x@example.com', 'partner')"
        ),
        {"e": event_id},
    )
