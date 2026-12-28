import time
from collections import deque
from threading import Lock


class AttemptLimiter:
    """Counts attempts in memory: right for one server process, reset when it restarts."""

    def __init__(self, limit: int, window_seconds: int) -> None:
        self.limit = limit
        self.window = window_seconds
        self._attempts: dict[str, deque[float]] = {}
        self._lock = Lock()

    def hit(self, key: str) -> int:
        """Records an attempt. Returns 0 if allowed, otherwise the seconds to wait."""
        now = time.monotonic()
        with self._lock:
            if len(self._attempts) > 10_000:
                self._attempts = {k: v for k, v in self._attempts.items() if v[-1] > now - self.window}
            attempts = self._attempts.setdefault(key, deque())
            while attempts and attempts[0] <= now - self.window:
                attempts.popleft()
            if len(attempts) >= self.limit:
                return int(attempts[0] + self.window - now) + 1
            attempts.append(now)
            return 0

    def clear(self, key: str) -> None:
        with self._lock:
            self._attempts.pop(key, None)
