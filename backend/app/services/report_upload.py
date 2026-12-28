"""Checks an uploaded file and has it read by a separate process with a time limit."""

import json
import os
import subprocess
import sys
from pathlib import Path
from threading import BoundedSemaphore

from app.core.config import ROOT_DIR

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
# The reader never needs our secrets, so it only gets what it takes to start.
_ENV = {k: v for k, v in os.environ.items() if k.upper() in ("SYSTEMROOT", "PATH", "TEMP", "TMP", "TMPDIR", "LD_LIBRARY_PATH")}
_slots = BoundedSemaphore(2)


class UploadError(Exception):
    def __init__(self, message: str, status: int = 422) -> None:
        super().__init__(message)
        self.status = status


def read_file(data: bytes) -> dict:
    """Returns {"read_by", "rows"}. The file only ever exists in memory."""
    if not data.startswith(SIGNATURES):
        raise UploadError("Upload a PDF, JPG or PNG file.", 415)
    if not _slots.acquire(timeout=20):
        raise UploadError("Many reports are being read right now. Please try again in a minute.", 503)
    try:
        done = subprocess.run(
            [sys.executable, "-I", str(Path(__file__).with_name("report_reader.py")), str(ROOT_DIR / "data/tessdata")],
            input=data, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=TIMEOUT_SECONDS, env=_ENV,
        )
        result = json.loads(done.stdout.decode("utf8", "replace").strip().splitlines()[-1])
    except subprocess.TimeoutExpired:
        raise UploadError(MESSAGES["slow"]) from None
    except (IndexError, ValueError):  # the reader crashed before it could answer
        raise UploadError(MESSAGES["unreadable"]) from None
    finally:
        _slots.release()
    if "error" in result:
        raise UploadError(MESSAGES[result["error"]])
    return result
