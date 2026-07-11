import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from auth import create_access_token
from auth_middleware import JWTAuthMiddleware
from middleware import (
    ExpenseRateLimitMiddleware,
    FrontendCORSMiddleware,
    RequestLoggingMiddleware,
)
from schemas import (
    ExpenseCreate,
    ExpenseFilterResponse,
    ExpenseResponse,
    ExpenseUpdate,
    LoginResponse,
    MessageResponse,
    ProfileResponse,
    SignupResponse,
    TotalSpendingResponse,
    UserLogin,
    UserProfile,
    UserSignup,
)
from docs_ui import configure_docs
from database import init_db
from migrate_data import migrate_expenses_from_json
from store import store
from user_store import user_store

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    user_store.ensure_admin()
    migrate_expenses_from_json()
    yield


app = FastAPI(title="Expense Tracker API", docs_url=None, redoc_url=None, lifespan=lifespan)
configure_docs(app)
app.add_middleware(ExpenseRateLimitMiddleware)
app.add_middleware(JWTAuthMiddleware)
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(FrontendCORSMiddleware)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    errors = exc.errors()
    if errors:
        first_error = errors[0]
        field = ".".join(str(part) for part in first_error.get("loc", []) if part != "body")
        message = first_error.get("msg", "Validation error")
        detail = f"{field}: {message}" if field else message
    else:
        detail = "Validation error"
    return JSONResponse(status_code=400, content={"detail": detail})


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, _exc: Exception) -> JSONResponse:
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


def _to_user_profile(user: dict) -> UserProfile:
    return UserProfile(id=user["id"], name=user["name"], email=user["email"])


@app.post("/signup", response_model=SignupResponse, status_code=201)
def signup(user_data: UserSignup) -> SignupResponse:
    try:
        user = user_store.create(
            name=user_data.name,
            email=str(user_data.email),
            password=user_data.password,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return SignupResponse(
        message="User registered successfully",
        user=_to_user_profile(user),
    )


@app.post("/login", response_model=LoginResponse)
def login(credentials: UserLogin) -> LoginResponse:
    user = user_store.get_by_email(str(credentials.email))
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    authenticated = user_store.authenticate(str(credentials.email), credentials.password)
    if authenticated is None:
        raise HTTPException(status_code=401, detail="Invalid password")

    token = create_access_token(user_id=user["id"], email=user["email"])
    return LoginResponse(
        message="Login successful",
        access_token=token,
        user=_to_user_profile(user),
    )


@app.get("/profile", response_model=ProfileResponse)
def get_profile(request: Request) -> ProfileResponse:
    user = user_store.get_by_id(request.state.user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    return ProfileResponse(
        message="Profile retrieved successfully",
        user=_to_user_profile(user),
    )


def _is_admin(request: Request) -> bool:
    return user_store.is_admin(request.state.user_id)


def _to_expense_response(expense: dict, *, include_user_id: bool = False) -> ExpenseResponse:
    return ExpenseResponse(
        id=expense["id"],
        title=expense["title"],
        category=expense["category"],
        amount=expense["amount"],
        user_id=expense.get("user_id") if include_user_id else None,
    )


@app.post("/expenses", response_model=MessageResponse)
def create_expense(request: Request, expense: ExpenseCreate) -> MessageResponse:
    store.create(
        user_id=request.state.user_id,
        title=expense.title,
        category=expense.category,
        amount=expense.amount,
        expense_date=expense.date,
    )
    return MessageResponse(message="Expense created successfully")


@app.get("/expenses", response_model=list[ExpenseResponse])
def get_all_expenses(request: Request) -> list[ExpenseResponse]:
    admin = _is_admin(request)
    return [
        _to_expense_response(expense, include_user_id=admin)
        for expense in store.get_all(request.state.user_id, is_admin=admin)
    ]


@app.get("/expenses/filter", response_model=list[ExpenseFilterResponse])
def filter_expenses(request: Request, category: str = Query(...)) -> list[ExpenseFilterResponse]:
    admin = _is_admin(request)
    results = store.filter_by_category(category, request.state.user_id, is_admin=admin)
    return [ExpenseFilterResponse(**item) for item in results]


@app.get("/expenses/{expense_id}", response_model=ExpenseResponse)
def get_expense(request: Request, expense_id: int) -> ExpenseResponse:
    admin = _is_admin(request)
    expense = store.get_by_id(expense_id, request.state.user_id, is_admin=admin)
    if expense is None:
        raise HTTPException(status_code=404, detail="Expense not found")
    return _to_expense_response(expense, include_user_id=admin)


@app.put("/expenses/{expense_id}", response_model=MessageResponse)
def update_expense(
    request: Request, expense_id: int, updates: ExpenseUpdate
) -> MessageResponse:
    updated = store.update(
        expense_id,
        request.state.user_id,
        updates.model_dump(exclude_unset=True),
    )
    if updated is None:
        raise HTTPException(status_code=404, detail="Expense not found")
    return MessageResponse(message="Expense updated successfully")


@app.delete("/expenses/{expense_id}", response_model=MessageResponse)
def delete_expense(request: Request, expense_id: int) -> MessageResponse:
    deleted = store.delete(expense_id, request.state.user_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Expense not found")
    return MessageResponse(message="Expense deleted successfully")


@app.get("/total-spending", response_model=TotalSpendingResponse)
def get_total_spending(request: Request) -> TotalSpendingResponse:
    admin = _is_admin(request)
    return TotalSpendingResponse(
        totalSpent=store.total_spending(request.state.user_id, is_admin=admin)
    )


@app.get("/spending-by-category")
def get_spending_by_category(request: Request) -> dict[str, float]:
    admin = _is_admin(request)
    return store.spending_by_category(request.state.user_id, is_admin=admin)


def run() -> None:
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)


if __name__ == "__main__":
    run()
