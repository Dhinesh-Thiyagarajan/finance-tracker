from collections import defaultdict
from sqlalchemy.orm import Session

from app.models import Transaction, TransactionType
from app.schemas import CategoryBreakdown, MonthlyTotal, SummaryOut


def get_summary(db: Session, user_id: int = None) -> SummaryOut:
    # All users see the shared ledger summary
    transactions = db.query(Transaction).all()

    total_income = 0.0
    total_expenses = 0.0
    category_totals: dict[str, float] = defaultdict(float)
    # monthly: {(year, month): {"income": float, "expenses": float}}
    monthly: dict[tuple, dict] = defaultdict(lambda: {"income": 0.0, "expenses": 0.0})

    for tx in transactions:
        if tx.type == TransactionType.income:
            total_income += tx.amount
        else:
            total_expenses += tx.amount

        category_totals[tx.category] += tx.amount

        key = (tx.date.year, tx.date.month)
        if tx.type == TransactionType.income:
            monthly[key]["income"] += tx.amount
        else:
            monthly[key]["expenses"] += tx.amount

    by_category = [
        CategoryBreakdown(category=cat, total=round(total, 2))
        for cat, total in sorted(category_totals.items(), key=lambda x: -x[1])
    ]

    monthly_totals = [
        MonthlyTotal(
            year=year,
            month=month,
            income=round(data["income"], 2),
            expenses=round(data["expenses"], 2),
            balance=round(data["income"] - data["expenses"], 2),
        )
        for (year, month), data in sorted(monthly.items())
    ]

    # 5 most recent transactions (return as raw ORM objects; UI router converts to dicts)
    recent = sorted(transactions, key=lambda t: t.date, reverse=True)[:5]

    return SummaryOut(
        total_income=round(total_income, 2),
        total_expenses=round(total_expenses, 2),
        balance=round(total_income - total_expenses, 2),
        by_category=by_category,
        monthly_totals=monthly_totals,
        recent_transactions=recent,
    )
