"""Seed idempotente: pode rodar quantas vezes for preciso sem erro e sem duplicar contas."""

from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.ids import new_id
from app.models.user import ROLE_ORGANIZER, ROLE_PARTICIPANT, User
from app.repositories.user_repository import UserRepository
from app.services.auth_service import hash_password, verify_password

SEED_PASSWORD = "catraca123"
SEED_USERS = [
    ("Organizador A", "org.a@catraca.test", ROLE_ORGANIZER),
    ("Organizador B", "org.b@catraca.test", ROLE_ORGANIZER),
    ("Participante", "participante@catraca.test", ROLE_PARTICIPANT),
]


def run_seed(db: Session) -> None:
    users = UserRepository(db)
    for name, email, role in SEED_USERS:
        user = users.get_by_email(email)
        if user is None:
            users.add(
                User(
                    id=new_id("usr"),
                    name=name,
                    email=email,
                    password_hash=hash_password(SEED_PASSWORD),
                    role=role,
                )
            )
            continue
        user.name, user.role = name, role
        if not verify_password(SEED_PASSWORD, user.password_hash):
            user.password_hash = hash_password(SEED_PASSWORD)
    db.commit()


def main() -> None:
    with SessionLocal() as db:
        run_seed(db)
    print("seed: ok (org.a, org.b, participante)")


if __name__ == "__main__":
    main()
