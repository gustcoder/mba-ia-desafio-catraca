from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import require_organizer, require_user, session_token
from app.api.schemas import LoginIn, SignupIn, UserOut
from app.config import get_settings
from app.db import get_db
from app.models.user import User, UserSession
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api", tags=["auth"])


def _set_session_cookie(response: Response, session: UserSession) -> None:
    settings = get_settings()
    response.set_cookie(
        settings.session_cookie_name,
        session.id,
        max_age=settings.session_ttl_days * 86400,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        path="/",
    )


def _user_out(user: User) -> UserOut:
    return UserOut(id=user.id, name=user.name, email=user.email, role=user.role)


@router.post("/auth/signup", status_code=status.HTTP_201_CREATED, response_model=UserOut)
def signup(body: SignupIn, response: Response, db: Session = Depends(get_db)) -> UserOut:
    user, session = AuthService(db).signup_participant(body.name, body.email, body.password)
    _set_session_cookie(response, session)
    return _user_out(user)


@router.post("/auth/login", response_model=UserOut)
def login(body: LoginIn, response: Response, db: Session = Depends(get_db)) -> UserOut:
    user, session = AuthService(db).login(body.email, body.password)
    _set_session_cookie(response, session)
    return _user_out(user)


@router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, db: Session = Depends(get_db)) -> Response:
    AuthService(db).logout(session_token(request))
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    response.delete_cookie(get_settings().session_cookie_name, path="/")
    return response


@router.get("/auth/me", response_model=UserOut)
def me(user: User = Depends(require_user)) -> UserOut:
    return _user_out(user)


@router.get("/organizer/ping")
def organizer_ping(user: User = Depends(require_organizer)) -> dict:
    return {"ok": True, "organizer": user.name}
