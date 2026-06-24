from __future__ import annotations

from datetime import date as Date

from pydantic import BaseModel


class ExpenseCreate(BaseModel):
    title: str
    category: str
    amount: float
    date: Date


class ExpenseUpdate(BaseModel):
    title: str | None = None
    category: str | None = None
    amount: float | None = None
    date: Date | None = None


class ExpenseResponse(BaseModel):
    id: int
    title: str
    category: str
    amount: float


class ExpenseFilterResponse(BaseModel):
    title: str
    amount: float


class MessageResponse(BaseModel):
    message: str


class TotalSpendingResponse(BaseModel):
    totalSpent: float
