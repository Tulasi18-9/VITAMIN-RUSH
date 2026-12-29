import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request

from app.api.deps import CurrentUser, DbSession, read_upload
from app.core.biomarkers import TESTS
from app.core.rate_limit import AttemptLimiter
from app.models import Report
from app.schemas.report import ProgressRead, ReportFoods, ReportRead, ReportSummary, ReportUpdate, TestInfo
from app.services import reports as service
from app.services.file_worker import UploadError
from app.services.foods import curated_foods
from app.services.report_foods import food_ideas
from app.services.report_upload import MAX_BYTES

router = APIRouter(prefix="/reports", tags=["reports"])
upload_limiter = AttemptLimiter(limit=10, window_seconds=10 * 60)
FILE_BODY = {
    "requestBody": {
        "required": True,
        "content": {t: {"schema": {"type": "string", "format": "binary"}} for t in ("application/pdf", "image/jpeg", "image/png")},
    }
}


async def read_body(request: Request, user: CurrentUser) -> bytes:
    return await read_upload(request, upload_limiter, str(user.id), MAX_BYTES)


def owned_report(db: DbSession, user: CurrentUser, report_id: uuid.UUID) -> Report:
    report = service.get_report(db, user, report_id)
    if report is None:
        raise HTTPException(404, "We could not find that report.")
    return report


OwnedReport = Annotated[Report, Depends(owned_report)]


@router.post("/upload", status_code=201, openapi_extra=FILE_BODY, summary="Read a PDF, JPG or PNG report. The file is not kept")
def upload(db: DbSession, user: CurrentUser, data: Annotated[bytes, Depends(read_body)]) -> ReportRead:
    try:
        return service.create_report(db, user, data)
    except UploadError as error:
        raise HTTPException(error.status, str(error)) from None


@router.get("/tests", summary="Tests the app can explain, with their units")
def tests() -> list[TestInfo]:
    return [TestInfo(id=t.id, label=t.label, units=list(t.units)) for t in TESTS]


@router.get("", summary="Your reports, newest first")
def list_reports(db: DbSession, user: CurrentUser) -> list[ReportSummary]:
    return service.list_reports(db, user)


@router.get("/progress", summary="How each test changed between your checked reports")
def progress(db: DbSession, user: CurrentUser) -> ProgressRead:
    return service.progress(db, user)


@router.get("/{report_id}")
def read_report(report: OwnedReport) -> ReportRead:
    return service.to_read(report)


@router.get("/{report_id}/foods", summary="What to eat after this report")
def report_foods(db: DbSession, user: CurrentUser, report: OwnedReport) -> ReportFoods:
    if not report.checked:
        raise HTTPException(409, "Check the numbers first, then we can suggest foods.")
    return food_ideas(report, curated_foods(db), user.profile)


@router.put("/{report_id}", summary="Save the numbers after checking them")
def save_report(db: DbSession, report: OwnedReport, data: ReportUpdate) -> ReportRead:
    return service.save_checked(db, report, data)


@router.delete("/{report_id}", status_code=204)
def delete_report(db: DbSession, report: OwnedReport) -> None:
    db.delete(report)
    db.commit()
