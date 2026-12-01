import threading
import time

from app.core.errors import AppError


class RateLimiter:
    def __init__(self) -> None:
        self._hits: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    def check(self, key: str, limit: int, window_seconds: int = 60) -> None:
        now = time.monotonic()
        with self._lock:
            recent = [stamp for stamp in self._hits.get(key, []) if now - stamp < window_seconds]
            if len(recent) >= limit:
                raise AppError(
                    "RATE_LIMITED",
                    "Too many attempts. Try again shortly.",
                    429,
                )
            recent.append(now)
            self._hits[key] = recent


auth_rate_limiter = RateLimiter()
