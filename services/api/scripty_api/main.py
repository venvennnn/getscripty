import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from scripty_api import __version__
from scripty_api.catalog import load_catalog
from scripty_api.db.session import get_engine
from scripty_api.logging_config import setup_logging, setup_sentry
from scripty_api.routes import auth, catalog, media, projects, scans, workspaces
from scripty_api.settings import get_settings
from scripty_api.storage import get_storage

logger = logging.getLogger("scripty")


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    setup_logging(settings)
    setup_sentry(settings)
    if settings.auto_migrate:
        from scripty_api.migrate import upgrade_database

        upgrade_database()
    if settings.storage_backend == "s3":
        try:
            get_storage().ensure_ready()
        except Exception as exc:
            logger.error("storage is not ready", extra={"error_type": type(exc).__name__})
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    setup_logging(settings)
    app = FastAPI(title="Scripty API", version=__version__, lifespan=lifespan)
    app.state.catalog = load_catalog(settings.resolved_config_dir())
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_list(),
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.middleware("http")
    async def no_store(request, call_next):  # type: ignore[no-untyped-def]
        response = await call_next(request)
        if request.url.path.startswith("/v1"):
            response.headers["Cache-Control"] = "no-store"
        return response

    for route in (auth.router, workspaces.router, projects.router, media.router, scans.router):
        app.include_router(route, prefix="/v1")
    app.include_router(catalog.router, prefix="/v1")

    @app.get("/")
    def root() -> dict[str, str]:
        return {"service": "scripty-api", "version": __version__}

    @app.get("/health")
    def health() -> JSONResponse:
        database = _ping_database()
        redis_status = _ping_redis()
        storage = _ping_storage()
        if database != "ok":
            status = "unavailable"
            code = 503
        elif redis_status == "ok" and storage == "ok":
            status = "ok"
            code = 200
        else:
            status = "degraded"
            code = 200
        return JSONResponse(
            status_code=code,
            content={
                "status": status,
                "database": database,
                "redis": redis_status,
                "storage": storage,
            },
        )

    return app


def _ping_database() -> str:
    try:
        with get_engine().connect() as connection:
            connection.execute(text("SELECT 1"))
        return "ok"
    except Exception:
        return "unavailable"


def _ping_redis() -> str:
    try:
        from redis import Redis

        client = Redis.from_url(
            get_settings().redis_url,
            socket_connect_timeout=1,
            socket_timeout=1,
        )
        client.ping()
        return "ok"
    except Exception:
        return "unavailable"


def _ping_storage() -> str:
    try:
        get_storage().ping()
        return "ok"
    except Exception:
        return "unavailable"


app = create_app()
