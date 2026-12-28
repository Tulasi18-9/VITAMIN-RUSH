from typing import Annotated
from urllib.parse import urlsplit

from fastapi import Depends, HTTPException, Request, Response
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.rate_limit import AttemptLimiter
from app.database import get_db
from app.models import User
from app.services.auth import user_from_token

SESSION_COOKIE = "vr_session"
COOKIE_PATH = "/api"

DbSession = Annotated[Session, Depends(get_db)]


def check_origin(request: Request) -> None:
    """Blocks other websites from sending changes with a visitor's login cookie."""
    origin = request.headers.get("origin")
    if request.method in ("GET", "HEAD", "OPTIONS") or not origin:
        return
    if origin not in get_settings().cors_origin_list and urlsplit(origin).netloc != request.headers.get("host"):
        raise HTTPException(403, "This request came from a website that is not allowed.")


def get_optional_user(request: Request, response: Response, db: DbSession) -> User | None:
    response.headers["Cache-Control"] = "no-store"
    return user_from_token(db, request.cookies.get(SESSION_COOKIE))


OptionalUser = Annotated[User | None, Depends(get_optional_user)]


def get_current_user(user: OptionalUser) -> User:
    if user is None:
        raise HTTPException(401, "Please log in to continue.")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


async def read_upload(request: Request, limiter: AttemptLimiter, key: str, max_bytes: int) -> bytes:
    """Reads the raw file into memory and stops as soon as it is too big. Form uploads could spill onto the disk."""
    if wait := limiter.hit(key):
        raise HTTPException(429, f"Too many uploads. Try again in {wait // 60 + 1} minutes.", headers={"Retry-After": str(wait)})
    data = bytearray()
    async for chunk in request.stream():
        data += chunk
        if len(data) > max_bytes:
            raise HTTPException(413, f"This file is larger than {max_bytes // 1024 // 1024} MB.")
    return bytes(data)
