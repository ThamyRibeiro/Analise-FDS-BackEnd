from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.modules.ai.factory import create_ai_assistance_service
from app.modules.analyses.router import router as analyses_router
from app.modules.analyses.service import AnalysisService
from app.modules.auth.password import PasswordService
from app.modules.auth.router import router as auth_router
from app.modules.health.router import router as health_router
from app.shared.config import Settings, get_settings
from app.shared.database import create_database_engine, create_session_factory
from app.shared.errors import register_exception_handlers
from app.shared.http import SecurityAndMetricsMiddleware
from app.shared.logging import configure_logging
from app.shared.rate_limit import ConcurrencyLimiter, InMemoryRateLimiter


def create_app(settings: Settings | None = None) -> FastAPI:
    app_settings = settings or get_settings()
    configure_logging(app_settings.log_level)
    engine = create_database_engine(app_settings)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        yield
        await engine.dispose()

    app = FastAPI(
        title=app_settings.app_name,
        version=app_settings.app_version,
        docs_url="/docs" if app_settings.docs_enabled else None,
        redoc_url="/redoc" if app_settings.docs_enabled else None,
        openapi_url="/openapi.json" if app_settings.docs_enabled else None,
        lifespan=lifespan,
    )
    app.state.settings = app_settings
    app.state.engine = engine
    app.state.session_factory = create_session_factory(engine)
    app.state.password_service = PasswordService()
    app.state.auth_rate_limiter = InMemoryRateLimiter(
        requests=app_settings.auth_rate_limit_requests,
        window_seconds=app_settings.auth_rate_limit_window_seconds,
    )
    app.state.analysis_rate_limiter = InMemoryRateLimiter(
        requests=app_settings.analysis_rate_limit_requests,
        window_seconds=app_settings.analysis_rate_limit_window_seconds,
    )
    app.state.analysis_concurrency_limiter = ConcurrencyLimiter(
        limit=app_settings.analysis_concurrency_limit
    )
    app.state.analysis_service = AnalysisService(
        ai_service=create_ai_assistance_service(app_settings)
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[] if app_settings.cors_allow_all else app_settings.cors_origins,
        allow_origin_regex=r"https?://.+" if app_settings.cors_allow_all else None,
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type"],
    )
    app.add_middleware(
        SecurityAndMetricsMiddleware,
        production=app_settings.environment == "production",
    )
    register_exception_handlers(app)
    app.include_router(health_router, prefix=app_settings.api_v1_prefix)
    app.include_router(auth_router, prefix=app_settings.api_v1_prefix)
    app.include_router(analyses_router, prefix=app_settings.api_v1_prefix)
    return app


app = create_app()
