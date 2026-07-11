import json
import logging
from collections.abc import Awaitable, Callable
from datetime import date
from pathlib import Path
from threading import Lock

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

logger = logging.getLogger("expense_tracker.request")
rate_limit_logger = logging.getLogger("expense_tracker.rate_limit")

ALLOWED_ORIGIN = "http://localhost:3000"
ALLOWED_METHODS = "GET, POST, PUT, DELETE"
ALLOWED_HEADERS = "Content-Type, Authorization"
CREATE_EXPENSE_PATH = "/expenses"
MAX_EXPENSES_PER_DAY = 5
RATE_LIMIT_FILE = Path(__file__).parent / "data" / "rate_limits.json"


def _get_client_id(request: Request) -> str:
    forwarded_for = request.headers.get("x-forwarded-for")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    if request.client:
        return request.client.host
    return "unknown"


class ExpenseRateLimiter:
    def __init__(
        self,
        max_per_day: int = MAX_EXPENSES_PER_DAY,
        data_file: Path = RATE_LIMIT_FILE,
    ) -> None:
        self._max_per_day = max_per_day
        self._data_file = data_file
        self._counts: dict[str, tuple[str, int]] = {}
        self._lock = Lock()
        self._load()

    def _today(self) -> str:
        return date.today().isoformat()

    def _load(self) -> None:
        if not self._data_file.exists():
            return

        with self._data_file.open(encoding="utf-8") as file:
            data = json.load(file)

        self._counts = {
            client_id: (entry["date"], entry["count"])
            for client_id, entry in data.items()
        }

    def _save(self) -> None:
        data = {
            client_id: {"date": entry[0], "count": entry[1]}
            for client_id, entry in self._counts.items()
        }
        with self._data_file.open("w", encoding="utf-8") as file:
            json.dump(data, file, indent=2)

    def get_count(self, client_id: str) -> int:
        with self._lock:
            entry = self._counts.get(client_id)
            if entry is None or entry[0] != self._today():
                return 0
            return entry[1]

    def try_acquire(self, client_id: str) -> bool:
        """Reserve one daily create slot. Returns False when limit is already reached."""
        with self._lock:
            today = self._today()
            entry = self._counts.get(client_id)

            if entry is None or entry[0] != today:
                self._counts[client_id] = (today, 1)
                self._save()
                return True

            if entry[1] >= self._max_per_day:
                return False

            self._counts[client_id] = (today, entry[1] + 1)
            self._save()
            return True

    def release(self, client_id: str) -> None:
        """Return a reserved slot when the create request did not succeed."""
        with self._lock:
            today = self._today()
            entry = self._counts.get(client_id)
            if entry is None or entry[0] != today or entry[1] <= 0:
                return

            new_count = entry[1] - 1
            if new_count == 0:
                self._counts.pop(client_id, None)
            else:
                self._counts[client_id] = (today, new_count)
            self._save()


expense_rate_limiter = ExpenseRateLimiter()


class ExpenseRateLimitMiddleware(BaseHTTPMiddleware):
    """Limit each client to 5 expense creations per calendar day."""

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        if request.method != "POST" or request.url.path != CREATE_EXPENSE_PATH:
            return await call_next(request)

        client_id = str(getattr(request.state, "user_id", None) or _get_client_id(request))
        if not expense_rate_limiter.try_acquire(client_id):
            rate_limit_logger.warning(
                "Rate limit reached for client %s (%s/%s expenses today)",
                client_id,
                expense_rate_limiter.get_count(client_id),
                MAX_EXPENSES_PER_DAY,
            )
            return JSONResponse(
                status_code=429,
                content={
                    "detail": f"Daily expense limit reached ({MAX_EXPENSES_PER_DAY} per day)",
                },
            )

        response = await call_next(request)

        if response.status_code >= 300:
            expense_rate_limiter.release(client_id)

        return response


def _format_body(body: bytes) -> str | None:
    if not body:
        return None
    try:
        return json.dumps(json.loads(body.decode()), separators=(",", ":"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return body.decode(errors="replace")


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Log request body, response body, and parameters for each endpoint call."""

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        if request.method == "OPTIONS":
            return await call_next(request)

        request_body = _format_body(await request.body())
        query_params = dict(request.query_params) or None

        response = await call_next(request)

        path_params = dict(request.path_params) or None
        params: dict[str, dict[str, str | int]] = {}
        if query_params:
            params["query"] = query_params
        if path_params:
            params["path"] = path_params

        response_body_bytes = b""
        async for chunk in response.body_iterator:
            response_body_bytes += chunk

        logger.info(
            "%s %s | params=%s | request_body=%s | response_body=%s | status=%s",
            request.method,
            request.url.path,
            params or None,
            request_body,
            _format_body(response_body_bytes),
            response.status_code,
        )

        return Response(
            content=response_body_bytes,
            status_code=response.status_code,
            headers=dict(response.headers),
            media_type=response.media_type,
        )


class FrontendCORSMiddleware(BaseHTTPMiddleware):
    """Custom CORS middleware for the frontend at http://localhost:3000.

    GET, POST, PUT, and DELETE are allowed only from this origin. Requests from
    other origins receive no CORS headers, so browser clients cannot call the API.
    """

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        origin = request.headers.get("origin")

        if origin != ALLOWED_ORIGIN:
            return await call_next(request)

        if request.method == "OPTIONS":
            return Response(
                status_code=204,
                headers={
                    "Access-Control-Allow-Origin": ALLOWED_ORIGIN,
                    "Access-Control-Allow-Methods": ALLOWED_METHODS,
                    "Access-Control-Allow-Headers": ALLOWED_HEADERS,
                    "Access-Control-Max-Age": "600",
                },
            )

        response = await call_next(request)
        response.headers["Access-Control-Allow-Origin"] = ALLOWED_ORIGIN
        return response
