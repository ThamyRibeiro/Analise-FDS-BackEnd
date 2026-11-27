import pytest
from app.shared.errors import AppError
from app.shared.rate_limit import ConcurrencyLimiter, InMemoryRateLimiter


def test_rate_limiter_blocks_and_releases_after_window() -> None:
    now = 10.0
    limiter = InMemoryRateLimiter(requests=2, window_seconds=5, clock=lambda: now)

    limiter.check("login:client")
    limiter.check("login:client")
    with pytest.raises(AppError) as exc_info:
        limiter.check("login:client")

    assert exc_info.value.code == "RATE_LIMIT_EXCEEDED"
    now = 16.0
    limiter.check("login:client")


def test_rate_limiter_separates_keys() -> None:
    limiter = InMemoryRateLimiter(requests=1, window_seconds=60, clock=lambda: 1.0)

    limiter.check("login:first")
    limiter.check("login:second")


def test_concurrency_limiter_enforces_capacity_and_releases() -> None:
    limiter = ConcurrencyLimiter(limit=1)

    assert limiter.acquire() is True
    assert limiter.acquire() is False
    limiter.release()
    assert limiter.acquire() is True
    limiter.release()


def test_concurrency_limiter_rejects_unbalanced_release() -> None:
    limiter = ConcurrencyLimiter(limit=1)

    with pytest.raises(RuntimeError, match="Não há análise ativa"):
        limiter.release()
