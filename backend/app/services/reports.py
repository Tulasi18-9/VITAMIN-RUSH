import uuid
from collections import defaultdict
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.biomarkers import BY_ID
from app.models import Biomarker, Report, User
from app.schemas.report import ProgressPoint, ProgressRead, ProgressSeries, ReportRead, ReportSummary, ReportUpdate, ResultRead
from app.services.file_worker import UploadError
from app.services.report_parser import find_date, find_results
from app.services.report_upload import read_file

MAX_REPORTS = 100
NOTES = [
    "Results are compared only with the range printed on your report. Ranges differ between labs, age groups and sexes.",
    "This is education, not a diagnosis. A doctor needs to read the results together with your health and history.",
    "If you feel unwell, or your lab marked a result as urgent, contact a doctor now.",
]
SUMMARIES = {
    "below": "Below the range printed on your report. This alone does not mean you have a deficiency or illness. Ask your doctor what it means for you.",
    "within": "Within the range printed on your report.",
    "above": "Above the range printed on your report. This alone does not mean you have an illness. Ask your doctor what it means for you.",
    "no_range": "We have no range from your report, so we cannot say how this compares. Ask your lab or doctor.",
}


def compare(row: Biomarker) -> str:
    if row.ref_low is None and row.ref_high is None:
        return "no_range"
    if row.ref_low is not None and row.value < row.ref_low:
        return "below"
    if row.ref_high is not None and row.value > row.ref_high:
        return "above"
    return "within"


def to_read(report: Report) -> ReportRead:
    results = []
    for row in report.biomarkers:
        test = BY_ID[row.test]
        result = ResultRead(
            label=test.label,
            **{f: getattr(row, f) for f in ("test", "value", "unit", "ref_low", "ref_high", "source_line", "unclear")},
        )
        if report.checked:
            result.status = compare(row)
            result.summary = SUMMARIES[result.status]
            result.about = test.about
            result.food_nutrient = test.nutrient if result.status == "below" else None
        results.append(result)
    return ReportRead(
        id=report.id, created_at=report.created_at, collected_on=report.collected_on, checked=report.checked,
        read_by=report.read_by, results=results, notes=NOTES if report.checked else [],
    )


def list_reports(db: Session, user: User) -> list[ReportSummary]:
    reports = db.scalars(
        select(Report).where(Report.user_id == user.id)
        .order_by(func.coalesce(Report.collected_on, func.date(Report.created_at)).desc(), Report.created_at.desc())
    )
    return [
        ReportSummary(
            id=r.id, created_at=r.created_at, collected_on=r.collected_on, checked=r.checked, result_count=len(r.biomarkers),
            outside_count=sum(compare(b) in ("below", "above") for b in r.biomarkers) if r.checked else None,
        )
        for r in reports
    ]


def progress(db: Session, user: User) -> ProgressRead:
    """Tests with results on at least two dates. Only checked numbers with a sample date are used."""
    reports = db.scalars(select(Report).where(Report.user_id == user.id).order_by(Report.collected_on, Report.created_at)).all()
    grouped: dict[tuple[str, str | None], list[ProgressPoint]] = defaultdict(list)
    for report in reports:
        if not report.checked or report.collected_on is None:
            continue
        for row in report.biomarkers:
            points = grouped[row.test, row.unit]
            # The same report uploaded twice is one result.
            if row.value is None or any(p.date == report.collected_on and p.value == row.value for p in points):
                continue
            points.append(ProgressPoint(
                report_id=report.id, date=report.collected_on, value=row.value, ref_low=row.ref_low, ref_high=row.ref_high, status=compare(row),
            ))
    order = {test: i for i, test in enumerate(BY_ID)}
    return ProgressRead(
        series=[
            ProgressSeries(test=test, label=BY_ID[test].label, unit=unit, points=points)
            for (test, unit), points in sorted(grouped.items(), key=lambda g: (order[g[0][0]], g[0][1] or ""))
            if len({p.date for p in points}) > 1
        ],
        unchecked=sum(not r.checked for r in reports), undated=sum(r.checked and r.collected_on is None for r in reports),
    )


def get_report(db: Session, user: User, report_id: uuid.UUID) -> Report | None:
    return db.scalar(select(Report).where(Report.id == report_id, Report.user_id == user.id))


def create_report(db: Session, user: User, data: bytes) -> ReportRead:
    if db.scalar(select(func.count()).select_from(Report).where(Report.user_id == user.id)) >= MAX_REPORTS:
        raise UploadError(f"You have {MAX_REPORTS} saved reports. Delete one to add another.", 409)
    user_id = user.id
    db.commit()  # give the database connection back while the file is being read
    content = read_file(data)
    found = find_results(content["rows"])
    if not found:
        raise UploadError(
            "We found no nutrition results we can read in this file. Nothing was saved. If it is a photo, "
            "try a sharper one taken straight from above. We can only read reports in English."
        )
    report = Report(
        user_id=user_id, read_by=content["read_by"], collected_on=find_date(content["rows"], date.today()),
        biomarkers=[Biomarker(**row._asdict()) for row in found],
    )
    db.add(report)
    db.commit()
    return to_read(report)


def save_checked(db: Session, report: Report, data: ReportUpdate) -> ReportRead:
    db.refresh(report, with_for_update=True)
    existing = {row.test: row for row in report.biomarkers}
    rows = []
    for result in data.results:
        row = existing.get(result.test) or Biomarker(test=result.test)
        for field in ("value", "unit", "ref_low", "ref_high"):
            setattr(row, field, getattr(result, field))
        row.unclear = False
        rows.append(row)
    report.biomarkers = rows
    report.collected_on = data.collected_on
    report.checked = True
    db.commit()
    db.refresh(report)
    return to_read(report)
