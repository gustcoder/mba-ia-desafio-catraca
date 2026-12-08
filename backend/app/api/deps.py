from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db
from app.errors import Forbidden, Unauthorized
from app.models.user import ROLE_ORGANIZER, ROLE_PARTICIPANT, User
from app.services.auth_service import AuthService


def session_token(request: Request) -> str | None:
    return request.cookies.get(get_settings().session_cookie_name)


def current_user(request: Request, db: Session = Depends(get_db)) -> User | None:
    return AuthService(db).user_from_token(session_token(request))


def require_user(user: User | None = Depends(current_user)) -> User:
    if user is None:
        raise Unauthorized("unauthorized")
    return user


def require_participant(user: User = Depends(require_user)) -> User:
    if user.role != ROLE_PARTICIPANT:
        raise Forbidden("forbidden")
    return user


def require_organizer(user: User = Depends(require_user)) -> User:
    if user.role != ROLE_ORGANIZER:
        raise Forbidden("forbidden")
    return user
