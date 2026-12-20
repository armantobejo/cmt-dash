"""Auth router — login/logout via cmt_session cookie."""

from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse

router = APIRouter(prefix="/api", tags=["auth"])


@router.get("/login")
async def login_page(request: Request) -> JSONResponse:
    return JSONResponse({"message": "GET /login renders login form", "csrf": None})


@router.post("/login")
async def login_post(request: Request, response: Response) -> JSONResponse:
    """Set cmt_session cookie on success. Rate limiting handled in auth service."""
    return JSONResponse({"message": "login placeholder", "redirect": "/"})


@router.post("/logout")
async def logout_post(response: Response) -> JSONResponse:
    response.delete_cookie("cmt_session")
    return JSONResponse({"message": "logged out"})
