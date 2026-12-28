"""Opens uploaded files in a separate process, so an unsafe or broken file cannot harm the API."""

import json
import os
import subprocess
import sys
from pathlib import Path
from threading import BoundedSemaphore

# The worker never needs our secrets, so it only gets what it takes to start.
ENV = {k: v for k, v in os.environ.items() if k.upper() in ("SYSTEMROOT", "PATH", "TEMP", "TMP", "TMPDIR", "LD_LIBRARY_PATH")}
_slots = BoundedSemaphore(2)


class UploadError(Exception):
    def __init__(self, message: str, status: int = 422) -> None:
        super().__init__(message)
        self.status = status


def run_worker(script: str, *args: Path, data: bytes, timeout: float) -> dict:
    """Sends the file through memory and returns the JSON on the worker's last line, or {"error": code}."""
    if not _slots.acquire(timeout=20):
        raise UploadError("Many files are being read right now. Please try again in a minute.", 503)
    try:
        done = subprocess.run(
            [sys.executable, "-I", str(Path(__file__).with_name(script)), *map(str, args)],
            input=data, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=timeout, env=ENV,
        )
        return json.loads(done.stdout.decode("utf8", "replace").strip().splitlines()[-1])
    except subprocess.TimeoutExpired:
        return {"error": "slow"}
    except (IndexError, ValueError):  # it crashed before it could answer
        return {"error": "unreadable"}
    finally:
        _slots.release()
