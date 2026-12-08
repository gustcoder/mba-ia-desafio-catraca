import secrets
from datetime import timedelta

import bcrypt
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.clock import utcnow
from app.config import get_settings
from app.errors import Conflict, Unauthorized
from app.ids import new_id
from app.models.user import ROLE_PARTICIPANT, User, UserSession
from app.repositories.user_repository import SessionRepository, UserRepository


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), password_hash.encode())
    except ValueError:
        return False


def normalize_email(email: str) -> str:
    return email.strip().lower()


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.users = UserRepository(db)
        self.sessions = SessionRepository(db)

    def signup_participant(self, name: str, email: str, password: str) -> tuple[User, UserSession]:
        email = normalize_email(email)
        if self.users.get_by_email(email):
            raise Conflict("email_taken")
        user = User(
            id=new_id("usr"),
            name=name.strip(),
            email=email,
            password_hash=hash_password(password),
            role=ROLE_PARTICIPANT,
        )
        try:
            self.users.add(user)
        except IntegrityError as exc:  # corrida entre dois cadastros com o mesmo e-mail
            self.db.rollback()
            raise Conflict("email_taken") from exc
        session = self._open_session(user)
        self.db.commit()
        return user, session

    def login(self, email: str, password: str) -> tuple[User, UserSession]:
        user = self.users.get_by_email(normalize_email(email))
        if not user or not verify_password(password, user.password_hash):
            raise Unauthorized("invalid_credentials")
        session = self._open_session(user)
        self.db.commit()
        return user, session

    def logout(self, token: str | None) -> None:
        if token:
            self.sessions.delete(token)
            self.db.commit()

    def user_from_token(self, token: str | None) -> User | None:
        if not token:
            return None
        session = self.sessions.get(token)
        if not session or session.expires_at <= utcnow():
            return None
        return self.users.get(session.user_id)

    def _open_session(self, user: User) -> UserSession:
        ttl = timedelta(days=get_settings().session_ttl_days)
        session = UserSession(id=secrets.token_urlsafe(32), user_id=user.id, expires_at=utcnow() + ttl)
        return self.sessions.add(session)
