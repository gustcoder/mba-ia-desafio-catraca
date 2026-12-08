"""Testes rodam contra um Postgres real (serviço db-test do docker-compose.gates.yml)."""

from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db import SessionLocal, engine
from app.main import app
from app.seed import run_seed


@pytest.fixture(scope="session", autouse=True)
def _migrate() -> None:
    with engine.begin() as conn:
        conn.execute(text("drop schema public cascade; create schema public;"))
    command.upgrade(Config("alembic.ini"), "head")


def _truncate_all() -> None:
    with engine.begin() as conn:
        tables = conn.execute(
            text(
                "select tablename from pg_tables where schemaname='public' and tablename <> 'alembic_version'"
            )
        ).scalars()
        names = ", ".join(f'"{t}"' for t in tables)
        if names:
            conn.execute(text(f"truncate {names} restart identity cascade"))


@pytest.fixture(autouse=True)
def _clean_db() -> Iterator[None]:
    _truncate_all()
    with SessionLocal() as db:
        run_seed(db)
    yield


@pytest.fixture
def db() -> Iterator[Session]:
    with SessionLocal() as session:
        yield session


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c


def login(client: TestClient, email: str, password: str = "catraca123") -> TestClient:
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return client


@pytest.fixture
def org_a(client: TestClient) -> TestClient:
    return login(client, "org.a@catraca.test")


@pytest.fixture
def org_b() -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield login(c, "org.b@catraca.test")


@pytest.fixture
def participant() -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield login(c, "participante@catraca.test")
