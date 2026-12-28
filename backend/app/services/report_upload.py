"""Checks an uploaded report and has it read by a separate process with a time limit."""

from app.core.config import ROOT_DIR
from app.services.file_worker import UploadError, run_worker

MAX_BYTES = 10 * 1024 * 1024
TIMEOUT_SECONDS = 45
SIGNATURES = (b"%PDF-", b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n")
MESSAGES = {
    "locked": "This PDF has a password. Save a copy without one and upload that.",
    "too_long": "This PDF has more than 20 pages. Upload only the pages with results.",
    "too_many_scans": "This PDF has more than 6 scanned pages. Upload only the pages with results.",
    "too_big": "This picture is too large. Take a smaller photo and try again.",
    "unreadable": "We could not open this file. It may be damaged.",
    "slow": "This file took too long to read. Try fewer pages or a clearer photo.",
}


def read_file(data: bytes) -> dict:
    """Returns {"read_by", "rows"}. The file only ever exists in memory."""
    if not data.startswith(SIGNATURES):
        raise UploadError("Upload a PDF, JPG or PNG file.", 415)
    result = run_worker("report_reader.py", ROOT_DIR / "data/tessdata", data=data, timeout=TIMEOUT_SECONDS)
    if "error" in result:
        raise UploadError(MESSAGES[result["error"]])
    return result
