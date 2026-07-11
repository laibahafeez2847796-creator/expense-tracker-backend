from collections.abc import Awaitable, Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from auth import decode_access_token

PUBLIC_PATHS = {"/signup", "/login", "/docs", "/openapi.json"}
PUBLIC_PREFIXES = ("/static",)


def _is_public_path(path: str) -> bool:
    if path in PUBLIC_PATHS:
        return True
    return any(path.startswith(prefix) for prefix in PUBLIC_PREFIXES)


class JWTAuthMiddleware(BaseHTTPMiddleware):
    """Verify JWT tokens for all routes except signup, login, and docs."""

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        if request.method == "OPTIONS" or _is_public_path(request.url.path):
            return await call_next(request)

        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            return JSONResponse(
                status_code=401,
                content={"detail": "Authorization token required"},
            )

        token = auth_header.removeprefix("Bearer ").strip()
        payload, error = decode_access_token(token)

        if error == "expired":
            return JSONResponse(
                status_code=401,
                content={"detail": "Token has expired"},
            )

        if error == "invalid" or payload is None:
            return JSONResponse(
                status_code=401,
                content={"detail": "Invalid token"},
            )

        request.state.user_id = int(payload["sub"])
        request.state.user_email = payload["email"]
        return await call_next(request)
