import uuid

from fastapi import APIRouter, HTTPException

from app.api.deps import CurrentUser, DbSession
from app.core.rate_limit import AttemptLimiter
from app.models import ChatSession, User
from app.schemas.assistant import ChatReply, ChatRequest, SessionRead, SessionSummary
from app.services import assistant as service

router = APIRouter(prefix="/assistant", tags=["assistant"])
chat_limiter = AttemptLimiter(limit=30, window_seconds=60)


def _session(db: DbSession, user: User, session_id: uuid.UUID) -> ChatSession:
    session = service.get_session(db, user, session_id)
    if session is None:
        raise HTTPException(404, "We could not find that chat.")
    return session


@router.post("/chat", summary="Ask a food question. Leave out session_id to start a new chat")
def chat(db: DbSession, user: CurrentUser, data: ChatRequest) -> ChatReply:
    if wait := chat_limiter.hit(str(user.id)):
        raise HTTPException(429, f"That was a lot of questions. Try again in {wait} seconds.", headers={"Retry-After": str(wait)})
    try:
        return service.chat(db, user, data.message, data.session_id)
    except service.ChatError as error:
        raise HTTPException(error.status, str(error)) from None


@router.get("/sessions", summary="Your saved chats, newest first")
def sessions(db: DbSession, user: CurrentUser) -> list[SessionSummary]:
    return [SessionSummary.model_validate(s) for s in service.list_sessions(db, user)]


@router.get("/sessions/{session_id}")
def read_session(db: DbSession, user: CurrentUser, session_id: uuid.UUID) -> SessionRead:
    return SessionRead.model_validate(_session(db, user, session_id))


@router.delete("/sessions/{session_id}", status_code=204)
def delete_session(db: DbSession, user: CurrentUser, session_id: uuid.UUID) -> None:
    db.delete(_session(db, user, session_id))
    db.commit()
