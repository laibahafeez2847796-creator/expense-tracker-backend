from __future__ import annotations

from datetime import date as Date

from pydantic import BaseModel, EmailStr, Field


class UserSignup(BaseModel):
    name: str = Field(..., min_length=1)
    email: EmailStr
    password: str = Field(..., min_length=6)


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1)


class SignupResponse(BaseModel):
    message: str
    user: "UserProfile"


class LoginResponse(BaseModel):
    message: str
    access_token: str
    token_type: str = "bearer"
    user: "UserProfile"


class UserProfile(BaseModel):
    id: int
    name: str
    email: str


class ProfileResponse(BaseModel):
    message: str
    user: UserProfile


class ErrorResponse(BaseModel):
    detail: str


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
    user_id: int | None = None


class ExpenseFilterResponse(BaseModel):
    title: str
    amount: float


class MessageResponse(BaseModel):
    message: str


class TotalSpendingResponse(BaseModel):
    totalSpent: float
