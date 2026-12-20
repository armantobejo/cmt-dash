"""FastAPI application for CMT Dashboard."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from contextlib import asynccontextmanager

import os
import logging

from fastapi import FastAPI, Form, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .config import settings
from .database import init_schema
from .auth import STORE
from .middleware.logging import RequestLogMiddleware
from .schemas.auth import LoginRequest

# Import models to register SQLAlchemy metadata
from .models.user import User, Session as SessionModel  # noqa: F401

# Initialize database schema
init_schema()


# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("cmt.auth")

# FastAPI app with lifespan
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Configure application-level logging
    from .logging_config import configure as configure_logging
    configure_logging()
    print("Server started with user seeding from CMT_USERS.")
    yield

app = FastAPI(
    title="CMT Dashboard",
    description="Read-only dashboard over legacy FoxPro cargo/accounting databases",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(RequestLogMiddleware)

# Setup Jinja2 templates
templates = Jinja2Templates(directory="app/templates")

# Add static files
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# ----------------------------------------------------------------------
# Login endpoint
# ----------------------------------------------------------------------

@app.post("/login", status_code=302)
async def login(
    request: Request,
    response: Response,
    username: str = Form(...),
    password: str = Form(...),
):
    """Authenticate user and return session cookie.
    
    Uses pydantic LoginRequest for request validation, replicating
    Laravel's field validation rules with FastAPI's Form validation.
    """
    # Validate using pydantic LoginRequest model
    login_data = LoginRequest(username=username, password=password)
    token = STORE.authenticate(login_data.username, login_data.password)
    if not token:
        return JSONResponse({"detail": "Username or password incorrect"}, status_code=200)

    redirect = RedirectResponse(url="/", status_code=302)
    redirect.set_cookie(
        "cmt_session",
        token,
        httponly=True,
        samesite="lax",
        secure=settings.CMT_COOKIE_SECURE,
    )

    return redirect


# ----------------------------------------------------------------------
# Health check endpoint
# ----------------------------------------------------------------------


@app.get("/api/health")
async def health():
    return {"status": "ok"}


# ----------------------------------------------------------------------
# Simple HTML login page
# ----------------------------------------------------------------------


@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})