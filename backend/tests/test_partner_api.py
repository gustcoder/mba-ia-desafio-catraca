"""F05: API de parceiros (contrato fixo em /api/partner)."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.main import app
from tests.helpers import create_event, publish

EVENT_FIELDS = {"id", "name", "startsAt", "priceCents", "availableSeats"}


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


# --- autenticação ----------------------------------------------------------------------------
@pytest.mark.parametrize("headers", [{}, {"X-Api-Key": "errada"}, {"X-Api-Key": ""}])
def test_events_require_valid_key(anon: TestClient, headers: dict) -> None:
    r = anon.get("/api/partner/events", headers=headers)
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
    db.execute(text("update events set status = 'cancelled' where id = :id"), {"id": ev["id"]})
    db.commit()
    assert partner.get("/api/partner/events").json() == []
