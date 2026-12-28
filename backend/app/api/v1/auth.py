from fastapi import APIRouter, HTTPException, Request, Response

from app.api.deps import COOKIE_PATH, SESSION_COOKIE, DbSession, OptionalUser
from app.core.config import get_settings
from app.core.rate_limit import AttemptLimiter
from app.core.security import create_token
from app.models import User
from app.schemas.auth import LoginRequest, RegisterRequest, SessionRead, UserRead
from app.services.auth import EmailTakenError, authenticate, end_sessions, register_user, to_user_read

router = APIRouter(prefix="/auth", tags=["auth"])
login_limiter = AttemptLimiter(limit=10, window_seconds=15 * 60)


def _start_session(response: Response, user: User) -> UserRead:
    # HttpOnly keeps the token away from page scripts.
    response.set_cookie(
        SESSION_COOKIE,
        create_token(user.id, user.token_version),
        max_age=get_settings().session_days * 86_400,
        path=COOKIE_PATH,
        httponly=True,
        samesite="lax",
        secure=get_settings().secure_cookies,
    )
    response.headers["Cache-Control"] = "no-store"
    return to_user_read(user)


@router.post("/register", status_code=201)
def register(data: RegisterRequest, response: Response, db: DbSession) -> UserRead:
    try:
        user = register_user(db, data)
    except EmailTakenError:
        raise HTTPException(409, "An account with this email already exists. Try logging in.") from None
    return _start_session(response, user)


@router.post("/login")
def login(data: LoginRequest, request: Request, response: Response, db: DbSession) -> UserRead:
    key = f"{request.client.host if request.client else ''}|{data.email}"
    if wait := login_limiter.hit(key):
        minutes = -(-wait // 60)
        raise HTTPException(
            429,
            f"Too many attempts. Try again in {minutes} minute{'' if minutes == 1 else 's'}.",
            headers={"Retry-After": str(wait)},
        )
    user = authenticate(db, data)
    if user is None:
        raise HTTPException(401, "That email and password do not match.")
    login_limiter.clear(key)
    return _start_session(response, user)


@router.post("/logout", status_code=204, summary="Log out on every device")
def logout(response: Response, user: OptionalUser, db: DbSession) -> None:
    if user:
        end_sessions(db, user)
    response.delete_cookie(
        SESSION_COOKIE, path=COOKIE_PATH, httponly=True, samesite="lax", secure=get_settings().secure_cookies
    )


@router.get("/session", summary="Who is logged in? Returns null when nobody is")
def session(user: OptionalUser) -> SessionRead:
    return SessionRead(user=to_user_read(user) if user else None)
