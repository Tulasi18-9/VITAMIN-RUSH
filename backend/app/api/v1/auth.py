from fastapi import APIRouter, HTTPException, Request, Response

from app.api.deps import COOKIE_PATH, SESSION_COOKIE, CurrentUser, DbSession, OptionalUser
from app.core.config import get_settings
from app.core.rate_limit import AttemptLimiter
from app.core.security import create_token, verify_password
from app.models import User
from app.schemas.auth import ChangePassword, DeleteAccount, LoginRequest, RegisterRequest, SessionRead, UserRead
from app.services.auth import EmailTakenError, authenticate, change_password, delete_account, end_sessions, register_user, to_user_read

router = APIRouter(prefix="/auth", tags=["auth"])
login_limiter = AttemptLimiter(limit=10, window_seconds=15 * 60)
register_limiter = AttemptLimiter(limit=60, window_seconds=60 * 60)  # for everyone together, to slow down bots


def _check_limit(limiter: AttemptLimiter, key: str) -> None:
    if wait := limiter.hit(key):
        minutes = -(-wait // 60)
        message = f"Too many attempts. Try again in {minutes} minute{'' if minutes == 1 else 's'}."
        raise HTTPException(429, message, headers={"Retry-After": str(wait)})


def _attempt_key(request: Request, email: str) -> str:
    return f"{request.client.host if request.client else ''}|{email}"


def _confirm_password(request: Request, user: User, password: str) -> None:
    key = _attempt_key(request, user.email)
    _check_limit(login_limiter, key)
    if not verify_password(password, user.password_hash):
        raise HTTPException(403, "That is not your current password.")
    login_limiter.clear(key)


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


def _clear_cookie(response: Response) -> None:
    response.delete_cookie(SESSION_COOKIE, path=COOKIE_PATH, httponly=True, samesite="lax", secure=get_settings().secure_cookies)


@router.post("/register", status_code=201)
def register(data: RegisterRequest, response: Response, db: DbSession) -> UserRead:
    _check_limit(register_limiter, "all")
    try:
        user = register_user(db, data)
    except EmailTakenError:
        raise HTTPException(409, "An account with this email already exists. Try logging in.") from None
    return _start_session(response, user)


@router.post("/login")
def login(data: LoginRequest, request: Request, response: Response, db: DbSession) -> UserRead:
    key = _attempt_key(request, data.email)
    _check_limit(login_limiter, key)
    user = authenticate(db, data)
    if user is None:
        raise HTTPException(401, "That email and password do not match.")
    login_limiter.clear(key)
    return _start_session(response, user)


@router.post("/logout", status_code=204, summary="Log out on every device")
def logout(response: Response, user: OptionalUser, db: DbSession) -> None:
    if user:
        end_sessions(db, user)
    _clear_cookie(response)


@router.put("/password", summary="Change the password and log out other devices")
def new_password(data: ChangePassword, request: Request, response: Response, user: CurrentUser, db: DbSession) -> UserRead:
    _confirm_password(request, user, data.current_password.get_secret_value())
    change_password(db, user, data.new_password.get_secret_value())
    return _start_session(response, user)


@router.post("/delete", status_code=204, summary="Delete the account and everything saved in it")
def delete(data: DeleteAccount, request: Request, response: Response, user: CurrentUser, db: DbSession) -> None:
    _confirm_password(request, user, data.password.get_secret_value())
    delete_account(db, user)
    _clear_cookie(response)


@router.get("/session", summary="Who is logged in? Returns null when nobody is")
def session(user: OptionalUser) -> SessionRead:
    return SessionRead(user=to_user_read(user) if user else None)
