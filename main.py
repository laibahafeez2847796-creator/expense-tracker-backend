from fastapi import FastAPI, HTTPException, Query

from schemas import (
    ExpenseCreate,
    ExpenseFilterResponse,
    ExpenseResponse,
    ExpenseUpdate,
    MessageResponse,
    TotalSpendingResponse,
)
from store import store

app = FastAPI(title="Expense Tracker API")


def _to_expense_response(expense: dict) -> ExpenseResponse:
    return ExpenseResponse(
        id=expense["id"],
        title=expense["title"],
        category=expense["category"],
        amount=expense["amount"],
    )


@app.post("/expenses", response_model=MessageResponse)
def create_expense(expense: ExpenseCreate) -> MessageResponse:
    store.create(
        title=expense.title,
        category=expense.category,
        amount=expense.amount,
        expense_date=expense.date,
    )
    return MessageResponse(message="Expense created successfully")


@app.get("/expenses", response_model=list[ExpenseResponse])
def get_all_expenses() -> list[ExpenseResponse]:
    return [_to_expense_response(expense) for expense in store.get_all()]


@app.get("/expenses/filter", response_model=list[ExpenseFilterResponse])
def filter_expenses(category: str = Query(...)) -> list[ExpenseFilterResponse]:
    results = store.filter_by_category(category)
    return [ExpenseFilterResponse(**item) for item in results]


@app.get("/expenses/{expense_id}", response_model=ExpenseResponse)
def get_expense(expense_id: int) -> ExpenseResponse:
    expense = store.get_by_id(expense_id)
    if expense is None:
        raise HTTPException(status_code=404, detail="Expense not found")
    return _to_expense_response(expense)


@app.put("/expenses/{expense_id}", response_model=MessageResponse)
def update_expense(expense_id: int, updates: ExpenseUpdate) -> MessageResponse:
    updated = store.update(
        expense_id,
        updates.model_dump(exclude_unset=True),
    )
    if updated is None:
        raise HTTPException(status_code=404, detail="Expense not found")
    return MessageResponse(message="Expense updated successfully")


@app.delete("/expenses/{expense_id}", response_model=MessageResponse)
def delete_expense(expense_id: int) -> MessageResponse:
    deleted = store.delete(expense_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Expense not found")
    return MessageResponse(message="Expense deleted successfully")


@app.get("/total-spending", response_model=TotalSpendingResponse)
def get_total_spending() -> TotalSpendingResponse:
    return TotalSpendingResponse(totalSpent=store.total_spending())


@app.get("/spending-by-category")
def get_spending_by_category() -> dict[str, float]:
    return store.spending_by_category()


def run() -> None:
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)


if __name__ == "__main__":
    run()
