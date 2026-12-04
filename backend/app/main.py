from __future__ import annotations

import logging
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import (
    applications,
    auth,
    credit_risk,
    customers,
    dashboard,
    eligibility,
    emi,
    loan_products,
    loans,
    notifications,
    repayments,
    reports,
    users,
)
from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.utils.seed import seed_database


logger = logging.getLogger(__name__)
settings = get_settings()
_seed_lock = threading.Lock()


def _auto_seed_worker() -> None:
    with _seed_lock:
        db = SessionLocal()
        try:
            seed_database(db)
        except Exception as exc:
            logger.warning("Startup auto-seed skipped or failed: %s", exc)
            db.rollback()
        finally:
            db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    if settings.AUTO_SEED_ON_EMPTY and settings.ENVIRONMENT != "test":
        # Run seeding in background so Uvicorn binds $PORT immediately for Render health checks
        threading.Thread(target=_auto_seed_worker, daemon=True).start()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "Intelligent Loan Management & Credit Risk Analysis Platform (Educational FinTech Simulation)."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_origin_regex=settings.CORS_ORIGIN_REGEX or None,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": str(exc)},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected internal error occurred."},
    )


@app.get("/", tags=["System"])
def root():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "docs": "/docs",
        "health": "/api/health",
    }


@app.get("/api/health", tags=["System"])
def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "environment": settings.ENVIRONMENT,
        "disclaimer": "Educational FinTech simulation using synthetic data only.",
    }


api_routers = [
    auth.router,
    users.router,
    loan_products.router,
    applications.router,
    credit_risk.router,
    eligibility.router,
    emi.router,
    loans.router,
    repayments.router,
    customers.router,
    dashboard.router,
    reports.router,
    notifications.router,
]

for r in api_routers:
    app.include_router(r, prefix="/api")
