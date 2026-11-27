from collections import defaultdict, deque
from collections.abc import Callable
from threading import Lock
from time import monotonic

from app.shared.errors import AppError


class InMemoryRateLimiter:
    def __init__(
        self,
        *,
        requests: int,
        window_seconds: int,
        clock: Callable[[], float] = monotonic,
    ) -> None:
        self._requests = requests
        self._window_seconds = window_seconds
        self._clock = clock
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, key: str) -> None:
        now = self._clock()
        cutoff = now - self._window_seconds
        with self._lock:
            hits = self._hits[key]
            while hits and hits[0] <= cutoff:
                hits.popleft()
            if len(hits) >= self._requests:
                raise AppError(
                    code="RATE_LIMIT_EXCEEDED",
                    message="Muitas tentativas. Aguarde antes de tentar novamente.",
                    status_code=429,
                )
            hits.append(now)


class ConcurrencyLimiter:
    def __init__(self, *, limit: int) -> None:
        self._limit = limit
        self._active = 0
        self._lock = Lock()

    def acquire(self) -> bool:
        with self._lock:
            if self._active >= self._limit:
                return False
            self._active += 1
            return True

    def release(self) -> None:
        with self._lock:
            if self._active == 0:
                raise RuntimeError("Não há análise ativa para liberar.")
            self._active -= 1
