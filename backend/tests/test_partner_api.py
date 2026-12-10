"""F05: API de parceiros (contrato fixo em /api/partner)."""

import re
import threading
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import SessionLocal
from app.main import app
from app.models.charge import Charge
from app.models.ticket import Ticket
from tests.helpers import create_event, publish

EVENT_FIELDS = {"id", "name", "startsAt", "priceCents", "availableSeats"}
CARD_OK = "4000000000000004"
VALID_BODY = {"buyerEmail": "t2@example.com", "cardNumber": CARD_OK}
CODE_RE = re.compile(r"^[A-HJ-NP-Z2-9]{8}$")


def key_headers(key: str | None = None) -> dict[str, str]:
    return {"X-Api-Key": key if key is not None else get_settings().partner_api_key}


@pytest.fixture
def partner() -> Iterator[TestClient]:
    """Cliente sem sessão, com a chave de parceiro em todas as requisições."""
    with TestClient(app, headers=key_headers()) as c:
        yield c


@pytest.fixture
def anon() -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c


def published_event(org: TestClient, **kw) -> dict:
    ev = create_event(org, **kw)
    publish(org, ev["id"])
    return ev


def partner_buy(client: TestClient, event_id: str, body=VALID_BODY, **kw):
    return client.post(f"/api/partner/events/{event_id}/purchases", json=body, **kw)


def available(partner: TestClient, event_id: str) -> int:
    (ev,) = [e for e in partner.get("/api/partner/events").json() if e["id"] == event_id]
    return ev["availableSeats"]


def cancel_in_db(db: Session, event_id: str) -> None:
    db.execute(text("update events set status = 'cancelled' where id = :id"), {"id": event_id})
    db.commit()


# --- autenticação ----------------------------------------------------------------------------
BAD_KEYS = [{}, {"X-Api-Key": "errada"}, {"X-Api-Key": ""}]


@pytest.mark.parametrize("headers", BAD_KEYS)
def test_events_require_valid_key(anon: TestClient, headers: dict) -> None:
    r = anon.get("/api/partner/events", headers=headers)
    assert (r.status_code, r.json()) == (401, {"error": "unauthorized"})


@pytest.mark.parametrize("headers", BAD_KEYS)
def test_purchase_checks_key_before_anything(org_a: TestClient, anon: TestClient, headers: dict) -> None:
    ev = published_event(org_a)
    for event_id, body in [(ev["id"], VALID_BODY), ("evt_naoexiste", {"cardNumber": "123"})]:
        r = partner_buy(anon, event_id, body, headers=headers)
        assert (r.status_code, r.json()) == (401, {"error": "unauthorized"})
    r = anon.post(f"/api/partner/events/{ev['id']}/purchases", content=b"{quebrado", headers=headers)
    assert (r.status_code, r.json()) == (401, {"error": "unauthorized"})
    assert count_tickets(ev["id"]) == 0


@pytest.mark.parametrize("headers", BAD_KEYS)
def test_tickets_require_valid_key(org_a: TestClient, partner: TestClient, anon: TestClient, headers) -> None:
    ev = published_event(org_a)
    ticket_id = partner_buy(partner, ev["id"]).json()["ticketId"]
    for tid in [ticket_id, "tkt_naoexiste"]:
        r = anon.get(f"/api/partner/tickets/{tid}", headers=headers)
        assert (r.status_code, r.json()) == (401, {"error": "unauthorized"})


# --- listagem --------------------------------------------------------------------------------
def test_list_only_published_with_contract_fields(org_a: TestClient, partner: TestClient) -> None:
    draft = create_event(org_a, name="Rascunho")
    pub = published_event(org_a, name="Publicado", capacity=2, priceCents=10000)
    r = partner.get("/api/partner/events")
    assert r.status_code == 200
    events = r.json()
    assert [e["id"] for e in events] == [pub["id"]]
    assert draft["id"] not in {e["id"] for e in events}
    (ev,) = events
    assert set(ev) == EVENT_FIELDS
    assert isinstance(ev["id"], str)
    assert (ev["name"], ev["priceCents"], ev["availableSeats"]) == ("Publicado", 10000, 2)
    assert ev["startsAt"] == pub["startsAt"]


def test_list_excludes_cancelled(org_a: TestClient, partner: TestClient, db: Session) -> None:
    ev = published_event(org_a)
    cancel_in_db(db, ev["id"])
    assert partner.get("/api/partner/events").json() == []


# --- compra ----------------------------------------------------------------------------------
def count_tickets(event_id: str) -> int:
    with SessionLocal() as db:
        return db.query(Ticket).filter(Ticket.event_id == event_id).count()


def test_purchase_accepted_pending_without_account(org_a: TestClient, partner: TestClient) -> None:
    ev = published_event(org_a, capacity=2, priceCents=10000)
    r = partner_buy(partner, ev["id"])
    assert r.status_code == 202
    body = r.json()
    assert set(body) == {"ticketId", "code", "status"}
    assert body["status"] == "pending" and body["ticketId"].startswith("tkt_")
    assert CODE_RE.fullmatch(body["code"])
    assert available(partner, ev["id"]) == 1
    with SessionLocal() as db:
        t = db.get(Ticket, body["ticketId"])
        assert (t.user_id, t.channel, t.buyer_email, t.price_cents) == (
            None,
            "partner",
            "t2@example.com",
            10000,
        )
        charge = db.query(Charge).filter(Charge.ticket_id == t.id).one()
        assert (charge.status, charge.card_last4) == ("queued", "0004")


INVALID_BODIES = [
    {"buyerEmail": "t2@example.com", "cardNumber": "123"},
    {"buyerEmail": "t2@example.com", "cardNumber": "40000000000000041"},
    {"buyerEmail": "t2@example.com", "cardNumber": "400000000000000a"},
    {"buyerEmail": "t2@example.com", "cardNumber": 4000000000000004},
    {"cardNumber": CARD_OK},
    {"buyerEmail": "t2@example.com"},
    {"buyerEmail": "x", "cardNumber": CARD_OK},
    {"buyerEmail": 42, "cardNumber": CARD_OK},
    {},
    [],
    None,
    "texto",
]


@pytest.mark.parametrize("body", INVALID_BODIES)
def test_invalid_body_is_422(org_a: TestClient, partner: TestClient, body) -> None:
    ev = published_event(org_a)
    r = partner_buy(partner, ev["id"], body)
    assert (r.status_code, r.json()) == (422, {"error": "invalid_request"})
    assert count_tickets(ev["id"]) == 0


@pytest.mark.parametrize("raw", [b"{quebrado", b"", b"\xff\xfe", b'{"buyerEmail": "t2@example.com",}'])
def test_malformed_json_is_422(org_a: TestClient, partner: TestClient, raw: bytes) -> None:
    ev = published_event(org_a)
    r = partner.post(
        f"/api/partner/events/{ev['id']}/purchases", content=raw, headers={"Content-Type": "application/json"}
    )
    assert (r.status_code, r.json()) == (422, {"error": "invalid_request"})


def test_invalid_body_checked_before_event(partner: TestClient) -> None:
    for body in [{"buyerEmail": "t2@example.com", "cardNumber": "123"}, {}]:
        r = partner_buy(partner, "evt_naoexiste", body)
        assert (r.status_code, r.json()) == (422, {"error": "invalid_request"})
    r = partner.post("/api/partner/events/evt_naoexiste/purchases", content=b"{quebrado")
    assert (r.status_code, r.json()) == (422, {"error": "invalid_request"})


def test_unavailable_events_are_404(org_a: TestClient, partner: TestClient, db: Session) -> None:
    draft = create_event(org_a)
    cancelled = published_event(org_a)
    cancel_in_db(db, cancelled["id"])
    for event_id in ["evt_naoexiste", draft["id"], cancelled["id"]]:
        r = partner_buy(partner, event_id)
        assert (r.status_code, r.json()) == (404, {"error": "event_not_available"})
        assert count_tickets(event_id) == 0


def test_sold_out_is_409(org_a: TestClient, partner: TestClient) -> None:
    ev = published_event(org_a, capacity=1)
    assert partner_buy(partner, ev["id"]).status_code == 202
    r = partner_buy(partner, ev["id"])
    assert (r.status_code, r.json()) == (409, {"error": "sold_out"})
    assert available(partner, ev["id"]) == 0


def test_shares_seats_with_storefront(
    org_a: TestClient, participant: TestClient, partner: TestClient
) -> None:
    """X-D06: vitrine e API disputam a mesma lotação."""
    ev = published_event(org_a, capacity=2)
    r = participant.post(f"/api/events/{ev['id']}/purchases", json={"cardNumber": CARD_OK})
    assert r.status_code == 202
    assert available(partner, ev["id"]) == 1
    assert partner_buy(partner, ev["id"]).status_code == 202
    assert participant.get(f"/api/events/{ev['id']}").json()["availableSeats"] == 0
    r = participant.post(f"/api/events/{ev['id']}/purchases", json={"cardNumber": CARD_OK})
    assert (r.status_code, r.json()) == (409, {"error": "sold_out"})
    r = partner_buy(partner, ev["id"])
    assert (r.status_code, r.json()) == (409, {"error": "sold_out"})


# --- consulta de ingresso --------------------------------------------------------------------
TICKET_FIELDS = {"ticketId", "code", "eventId", "status", "checkedIn"}


def test_get_partner_ticket(org_a: TestClient, partner: TestClient) -> None:
    ev = published_event(org_a)
    bought = partner_buy(partner, ev["id"]).json()
    r = partner.get(f"/api/partner/tickets/{bought['ticketId']}")
    assert r.status_code == 200
    assert r.json() == {
        "ticketId": bought["ticketId"],
        "code": bought["code"],
        "eventId": ev["id"],
        "status": "pending",
        "checkedIn": False,
    }
    assert set(r.json()) == TICKET_FIELDS


def test_get_storefront_ticket(org_a: TestClient, participant: TestClient, partner: TestClient) -> None:
    ev = published_event(org_a)
    bought = participant.post(f"/api/events/{ev['id']}/purchases", json={"cardNumber": CARD_OK}).json()
    r = partner.get(f"/api/partner/tickets/{bought['ticketId']}")
    assert r.status_code == 200
    body = r.json()
    assert set(body) == TICKET_FIELDS
    assert (body["code"], body["eventId"], body["status"], body["checkedIn"]) == (
        bought["code"],
        ev["id"],
        "pending",
        False,
    )


def test_unknown_ticket_is_404(partner: TestClient) -> None:
    r = partner.get("/api/partner/tickets/tkt_naoexiste")
    assert (r.status_code, r.json()) == (404, {"error": "ticket_not_found"})


# --- concorrência (R07) ----------------------------------------------------------------------
@pytest.mark.parametrize("round_", range(2))
def test_concurrent_api_purchases_never_oversell(org_a: TestClient, round_: int) -> None:
    """30 compras simultâneas pela API, cada uma com seu TestClient, em lotação 5 → 5×202 e 25×409."""
    ev = published_event(org_a, capacity=5, name=f"Rajada API {round_}")
    barrier = threading.Barrier(30)
    statuses: list[int] = []
    lock = threading.Lock()

    def attempt(i: int) -> None:
        with TestClient(app, headers=key_headers()) as c:
            barrier.wait()
            r = partner_buy(c, ev["id"], {"buyerEmail": f"carga{i}@example.com", "cardNumber": CARD_OK})
        with lock:
            statuses.append(r.status_code)

    threads = [threading.Thread(target=attempt, args=(i,)) for i in range(30)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=60)
    assert sorted(statuses) == [202] * 5 + [409] * 25
    assert count_tickets(ev["id"]) == 5
    with TestClient(app, headers=key_headers()) as c:
        assert available(c, ev["id"]) == 0
