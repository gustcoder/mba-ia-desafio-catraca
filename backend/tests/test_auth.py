from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.models.user import User
from app.seed import run_seed


def test_health(client: TestClient) -> None:
    assert client.get("/api/health").json() == {"status": "ok"}


def test_signup_creates_participant_with_session(client: TestClient) -> None:
    r = client.post(
        "/api/auth/signup", json={"name": "Ana", "email": "Ana@Example.com", "password": "segredo1"}
    )
    assert r.status_code == 201
    assert r.json()["role"] == "participant"
    assert r.json()["email"] == "ana@example.com"
    assert "httponly" in r.headers["set-cookie"].lower()
    assert client.get("/api/auth/me").json()["name"] == "Ana"


def test_signup_duplicate_email(client: TestClient) -> None:
    body = {"name": "Ana", "email": "ana@example.com", "password": "segredo1"}
    assert client.post("/api/auth/signup", json=body).status_code == 201
    r = client.post("/api/auth/signup", json=body)
    assert (r.status_code, r.json()) == (409, {"error": "email_taken"})


def test_signup_with_seed_email_is_duplicate(client: TestClient) -> None:
    body = {"name": "X", "email": "org.a@catraca.test", "password": "segredo1"}
    r = client.post("/api/auth/signup", json=body)
    assert (r.status_code, r.json()) == (409, {"error": "email_taken"})


def test_signup_accepts_reserved_test_domain(client: TestClient) -> None:
    body = {"name": "X", "email": "nova@catraca.test", "password": "segredo1"}
    r = client.post("/api/auth/signup", json=body)
    assert r.status_code == 201


def test_signup_invalid_payloads(client: TestClient) -> None:
    for body in [
        {"name": "Ana", "email": "nao-e-email", "password": "segredo1"},
        {"name": "Ana", "email": "ana@example.com", "password": "123"},
        {"email": "ana@example.com", "password": "segredo1"},
        {"name": "", "email": "ana@example.com", "password": "segredo1"},
    ]:
        r = client.post("/api/auth/signup", json=body)
        assert (r.status_code, r.json()) == (422, {"error": "invalid_request"}), body


def test_login_wrong_password(client: TestClient) -> None:
    r = client.post("/api/auth/login", json={"email": "org.a@catraca.test", "password": "errada"})
    assert (r.status_code, r.json()) == (401, {"error": "invalid_credentials"})
    assert "set-cookie" not in r.headers


def test_logout_invalidates_session(client: TestClient) -> None:
    client.post("/api/auth/login", json={"email": "participante@catraca.test", "password": "catraca123"})
    cookie = client.cookies.get("catraca_session")
    assert client.post("/api/auth/logout").status_code == 204
    client.cookies.set("catraca_session", cookie)
    assert client.get("/api/auth/me").status_code == 401


def test_seed_accounts_roles(client: TestClient) -> None:
    for email, role in [
        ("org.a@catraca.test", "organizer"),
        ("org.b@catraca.test", "organizer"),
        ("participante@catraca.test", "participant"),
    ]:
        r = client.post("/api/auth/login", json={"email": email, "password": "catraca123"})
        assert r.status_code == 200 and r.json()["role"] == role


def test_seed_is_idempotent(db) -> None:
    run_seed(db)
    run_seed(db)
    assert db.scalar(select(func.count()).select_from(User)) == 3


def test_organizer_guard(client: TestClient, participant: TestClient, org_b: TestClient) -> None:
    assert client.get("/api/organizer/ping").status_code == 401
    assert participant.get("/api/organizer/ping").status_code == 403
    assert org_b.get("/api/organizer/ping").status_code == 200
