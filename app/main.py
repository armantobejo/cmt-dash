"""FastAPI application entry point — CORS + logging middleware + router registration."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db
from app.middleware.logging import LoggingMiddleware
from app.routers import (
    auth_router,
    health_router,
    ledger_router,
    performance_router,
    reference_router,
    reports_router,
    shipments_router,
    summary_router,
    users_router,
)

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="CMT Dashboard (FastAPI) — scaffold per Laravel API endpoints.",
    docs_url="/docs",
    redoc_url="/redoc",
)


# ---------------------------------------------------------------------------
# Middleware stack
# ---------------------------------------------------------------------------

app.add_middleware(LoggingMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Lifespan: init DB on startup
# ---------------------------------------------------------------------------

@app.on_event("startup")
async def startup():
    await init_db()


@app.on_event("shutdown")
async def shutdown():
    pass


# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------

app.include_router(health_router)
app.include_router(auth_router)
app.include_router(summary_router)
app.include_router(reference_router)
app.include_router(reports_router)
app.include_router(performance_router)
app.include_router(shipments_router)
app.include_router(ledger_router)
app.include_router(users_router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
