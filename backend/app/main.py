from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi.middleware import SlowAPIMiddleware

from app.config import get_settings
from app.persistence.mappers import start_mappers
from app.persistence.session import dispose_engine
from app.routers import ROUTERS
from app.shared.http.errors import register_error_handlers
from app.shared.http.middleware import RequestIdMiddleware
from app.shared.http.rate_limit import limiter
from app.shared.http.rpc import build_catch_all_router
from app.shared.logging import configure_logging


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
    yield
    await dispose_engine()


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)
    start_mappers()

    app = FastAPI(title="Team Task Tracker API", version="0.1.0", lifespan=lifespan)
    app.state.limiter = limiter
    register_error_handlers(app)

    app.add_middleware(SlowAPIMiddleware)
    if settings.cors_origins:
        app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins)
    app.add_middleware(RequestIdMiddleware)

    for router in ROUTERS:
        app.include_router(router)
    app.include_router(build_catch_all_router())  # must stay last
    return app


app = create_app()
