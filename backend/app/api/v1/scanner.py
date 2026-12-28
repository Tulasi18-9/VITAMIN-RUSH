from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request

from app.api.deps import CurrentUser, DbSession, read_upload
from app.core.rate_limit import AttemptLimiter
from app.schemas.scanner import ScanResult
from app.services.file_worker import UploadError
from app.services.scanner import MAX_BYTES, scan

router = APIRouter(prefix="/scanner", tags=["scanner"])
scan_limiter = AttemptLimiter(limit=20, window_seconds=10 * 60)
PHOTO_BODY = {
    "requestBody": {
        "required": True, "content": {t: {"schema": {"type": "string", "format": "binary"}} for t in ("image/jpeg", "image/png", "image/webp")},
    }
}


async def read_photo(request: Request, user: CurrentUser) -> bytes:
    return await read_upload(request, scan_limiter, str(user.id), MAX_BYTES)


@router.post("/analyze", openapi_extra=PHOTO_BODY, summary="Guess the dish in a photo. The photo is not kept")
def analyze(db: DbSession, user: CurrentUser, data: Annotated[bytes, Depends(read_photo)]) -> ScanResult:
    try:
        return scan(db, user, data)
    except UploadError as error:
        raise HTTPException(error.status, str(error)) from None
