from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.user import User, UserSession


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_email(self, email: str) -> User | None:
        return self.db.scalar(select(User).where(User.email == email))

    def get(self, user_id: str) -> User | None:
        return self.db.get(User, user_id)

    def add(self, user: User) -> User:
        self.db.add(user)
        self.db.flush()
        return user


class SessionRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, session: UserSession) -> UserSession:
        self.db.add(session)
        self.db.flush()
        return session

    def get(self, token: str) -> UserSession | None:
        return self.db.get(UserSession, token)

    def delete(self, token: str) -> None:
        self.db.execute(delete(UserSession).where(UserSession.id == token))
