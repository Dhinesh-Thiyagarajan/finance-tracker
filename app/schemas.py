from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, field_validator
from app.models import Role, TransactionType


# --- Auth ---

class Token(BaseModel):
    access_token: str
    token_type: str


# --- User ---

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    role: Role = Role.viewer


class UserOut(BaseModel):
    id: int
    username: str
    email: str
    role: Role
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Transaction ---

class TransactionCreate(BaseModel):
    amount: float
    type: TransactionType
    category: str
    date: date
    notes: Optional[str] = None

    @field_validator("amount")
    @classmethod
    def amount_must_be_positive(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("Amount must be greater than zero")
        return v

    @field_validator("category")
    @classmethod
    def category_must_not_be_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Category cannot be empty")
        return v.strip()


class TransactionUpdate(BaseModel):
    amount: Optional[float] = None
    type: Optional[TransactionType] = None
    category: Optional[str] = None
    date: Optional[date] = None
    notes: Optional[str] = None

    @field_validator("amount")
    @classmethod
    def amount_must_be_positive(cls, v: Optional[float]) -> Optional[float]:
        if v is not None and v <= 0:
            raise ValueError("Amount must be greater than zero")
        return v


class TransactionOut(BaseModel):
    id: int
    amount: float
    type: TransactionType
    category: str
    date: date
    notes: Optional[str]
    user_id: int
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Summary ---

class CategoryBreakdown(BaseModel):
    category: str
    total: float


class MonthlyTotal(BaseModel):
    year: int
    month: int
    income: float
    expenses: float
    balance: float


class SummaryOut(BaseModel):
    total_income: float
    total_expenses: float
    balance: float
    by_category: list[CategoryBreakdown]
    monthly_totals: list[MonthlyTotal]
    recent_transactions: list[TransactionOut]
