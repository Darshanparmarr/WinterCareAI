"""WinterCare AI - FastAPI application entry point.

Run from the backend/ folder:
    .\\.venv\\Scripts\\python.exe -m uvicorn app.main:app --reload --port 8000
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import models as _models  # noqa: F401 - registers every table on Base.metadata
from app.api import admin, ai, appeals, auth, distributions, donations, matching, meta, relief_requests, warmth_map, weather
from app.api.health import router as health_router
from app.core.config import get_settings
from app.database.base import Base
from app.database.session import engine
from app.services.errors import DomainError

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    # Create any missing tables (development convenience; a production setup would use migrations).
    Base.metadata.create_all(engine)
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Smart winter relief, donation and resource coordination API.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(DomainError)
async def handle_domain_error(_request: Request, exc: DomainError) -> JSONResponse:
    """Business-rule errors from services -> {"detail": "..."} with the matching HTTP status."""
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})


for router in (
    health_router,
    auth.router,
    meta.router,
    donations.router,
    relief_requests.router,
    admin.router,
    ai.router,
    matching.router,
    distributions.router,
    weather.router,
    warmth_map.router,
    appeals.router,
):
    app.include_router(router, prefix="/api")
