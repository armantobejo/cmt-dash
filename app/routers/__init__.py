"""Routers package — exports all domain routers."""

from app.routers.auth import router as auth_router
from app.routers.health import router as health_router
from app.routers.ledger import router as ledger_router
from app.routers.performance import router as performance_router
from app.routers.reference import router as reference_router
from app.routers.reports import router as reports_router
from app.routers.shipments import router as shipments_router
from app.routers.summary import router as summary_router
from app.routers.users import router as users_router

__all__ = [
    "auth_router",
    "health_router",
    "ledger_router",
    "performance_router",
    "reference_router",
    "reports_router",
    "shipments_router",
    "summary_router",
    "users_router",
]
