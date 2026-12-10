import secrets
from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import text

from app.db import engine


def future_iso(days: int = 30) -> str:
    return (datetime.now(UTC) + timedelta(days=days)).isoformat()


def past_iso(days: int = 1) -> str:
    return (datetime.now(UTC) - timedelta(days=days)).isoformat()


def create_event(client: TestClient, **overrides) -> dict:
    body = {
        "name": "Jazz no Porão",
        "startsAt": future_iso(),
        "venue": "Porão",
        "capacity": 2,
        "priceCents": 10000,
    }
    body.update(overrides)
    r = client.post("/api/organizer/events", json=body)
    assert r.status_code == 201, r.text
    return r.json()


def publish(client: TestClient, event_id: str) -> dict:
    r = client.post(f"/api/organizer/events/{event_id}/publish")
    assert r.status_code == 200, r.text
    return r.json()


def insert_ticket(event_id: str, status: str, ticket_id: str | None = None) -> None:
    """Simula ocupação direto no banco (usado antes de existir o fluxo de compra)."""
    tid = ticket_id or f"tkt_{secrets.token_hex(6)}"
    with engine.begin() as conn:
        conn.execute(
            text(
                "insert into tickets (id, event_id, status, created_at, code, price_cents, buyer_email,"
                " channel) values (:id, :e, :s, now(), :code, 1000, 'seed@example.com', 'partner')"
            ),
            {"id": tid, "e": event_id, "s": status, "code": secrets.token_hex(4).upper()},
        )
