import csv
import io
from collections import defaultdict
from datetime import date, datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Request, Form, Depends
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AuditLog, Budget, Role, Transaction, TransactionType, User
from app.schemas import TransactionCreate, TransactionUpdate
from app.auth import verify_password, create_access_token
from app.services import transaction_service, summary_service

router = APIRouter(prefix="/ui", tags=["UI"])
templates = Jinja2Templates(directory="app/templates")


# ---------- helpers ----------

def get_ui_user(request: Request, db: Session) -> Optional[User]:
    from app.auth import decode_token
    token = request.cookies.get("token")
    if not token:
        return None
    payload = decode_token(token)
    if not payload:
        return None
    return db.query(User).filter(User.id == payload.get("sub")).first()


def require_ui_user(request: Request, db: Session):
    user = get_ui_user(request, db)
    if not user:
        return RedirectResponse("/ui/login", status_code=302)
    return user


def log_action(db: Session, user: User, action: str, target: str, detail: str = None):
    db.add(AuditLog(user_id=user.id, username=user.username,
                    action=action, target=target, detail=detail))
    db.commit()


def tx_to_dict(tx) -> dict:
    return {
        "id": tx.id, "amount": tx.amount,
        "type": tx.type.value if hasattr(tx.type, "value") else tx.type,
        "category": tx.category, "date": str(tx.date),
        "notes": tx.notes, "user_id": tx.user_id, "created_at": str(tx.created_at),
    }


def build_summary_data(db: Session, user_id=None) -> dict:
    summary = summary_service.get_summary(db, user_id)
    recent_dicts = [
        {"id": tx.id, "amount": tx.amount,
         "type": tx.type.value if hasattr(tx.type, "value") else tx.type,
         "category": tx.category, "date": str(tx.date), "notes": tx.notes}
        for tx in summary.recent_transactions
    ]
    return {
        "total_income": summary.total_income,
        "total_expenses": summary.total_expenses,
        "balance": summary.balance,
        "by_category": summary.by_category,
        "monthly_totals": summary.monthly_totals,
        "recent_transactions": recent_dicts,
    }


# ---------- auth ----------

@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})


@router.post("/login")
def login_submit(request: Request, username: str = Form(...),
                 password: str = Form(...), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == username).first()
    if not user or not verify_password(password, user.hashed_password):
        return templates.TemplateResponse(
            "login.html", {"request": request, "error": "Invalid username or password"})
    token = create_access_token({"sub": str(user.id), "role": user.role})
    resp = RedirectResponse("/ui/dashboard", status_code=302)
    resp.set_cookie("token", token, httponly=True, max_age=86400)
    return resp


@router.get("/logout")
def logout():
    resp = RedirectResponse("/ui/login", status_code=302)
    resp.delete_cookie("token")
    return resp


# ---------- dashboard (all roles) ----------

@router.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request, db: Session = Depends(get_db)):
    user = require_ui_user(request, db)
    if isinstance(user, RedirectResponse):
        return user
    summary_data = build_summary_data(db)

    # Spending insights for current month
    today = date.today()
    this_month_txs = db.query(Transaction).filter(
        Transaction.date >= date(today.year, today.month, 1)
    ).all()
    top_expense = max((t for t in this_month_txs if t.type == TransactionType.expense),
                      key=lambda t: t.amount, default=None)

    # Budget alerts (admin sets budgets, everyone sees alerts)
    budgets = {b.category: b.monthly_limit for b in db.query(Budget).all()}
    cat_spend = defaultdict(float)
    for t in this_month_txs:
        if t.type == TransactionType.expense:
            cat_spend[t.category] += t.amount
    budget_alerts = [
        {"category": cat, "spent": round(cat_spend[cat], 2),
         "limit": lim, "pct": min(int(cat_spend[cat] / lim * 100), 100)}
        for cat, lim in budgets.items() if cat_spend[cat] > 0
    ]

    return templates.TemplateResponse("dashboard.html", {
        "request": request, "user": user, "summary": summary_data,
        "active": "dashboard", "top_expense": top_expense,
        "budget_alerts": budget_alerts,
        "total_tx_count": db.query(Transaction).count(),
    })


# ---------- transactions (all roles, CRUD admin only) ----------

@router.get("/transactions", response_class=HTMLResponse)
def transactions_page(
    request: Request,
    tx_type: Optional[str] = None, category: Optional[str] = None,
    start_date: Optional[date] = None, end_date: Optional[date] = None,
    skip: int = 0, limit: int = 20, db: Session = Depends(get_db),
):
    user = require_ui_user(request, db)
    if isinstance(user, RedirectResponse):
        return user

    tx_type_enum = TransactionType(tx_type) if tx_type in ("income", "expense") else None
    txs = transaction_service.get_transactions(db, None, tx_type_enum, category, start_date, end_date, skip, limit)
    total_count = transaction_service.get_transactions(db, None, tx_type_enum, category, start_date, end_date, 0, 9999)

    return templates.TemplateResponse("transactions.html", {
        "request": request, "user": user,
        "transactions": [tx_to_dict(t) for t in txs],
        "total_count": len(total_count),
        "filters": {"tx_type": tx_type, "category": category,
                    "start_date": start_date, "end_date": end_date},
        "skip": skip, "limit": limit, "active": "transactions",
    })


@router.post("/transactions/create")
def create_transaction(
    request: Request, amount: float = Form(...), tx_type: str = Form(..., alias="type"),
    category: str = Form(...), tx_date: str = Form(..., alias="date"),
    notes: Optional[str] = Form(None), db: Session = Depends(get_db),
):
    user = require_ui_user(request, db)
    if isinstance(user, RedirectResponse):
        return user
    if user.role != Role.admin:
        return RedirectResponse("/ui/transactions", status_code=302)
    parsed_date = date.fromisoformat(tx_date)
    data = TransactionCreate(amount=amount, type=tx_type, category=category, date=parsed_date, notes=notes or None)
    tx = transaction_service.create_transaction(db, data, user.id)
    log_action(db, user, "CREATE", f"Transaction #{tx.id}", f"{tx_type} ₹{amount} — {category}")
    return RedirectResponse("/ui/transactions", status_code=302)


@router.post("/transactions/{tx_id}/edit")
def edit_transaction(
    request: Request, tx_id: int, amount: float = Form(...),
    tx_type: str = Form(..., alias="type"), category: str = Form(...),
    tx_date: str = Form(..., alias="date"), notes: Optional[str] = Form(None),
    db: Session = Depends(get_db),
):
    user = require_ui_user(request, db)
    if isinstance(user, RedirectResponse):
        return user
    if user.role != Role.admin:
        return RedirectResponse("/ui/transactions", status_code=302)
    tx = transaction_service.get_transaction_by_id(db, tx_id)
    if tx:
        parsed_date = date.fromisoformat(tx_date)
        data = TransactionUpdate(amount=amount, type=tx_type, category=category, date=parsed_date, notes=notes or None)
        transaction_service.update_transaction(db, tx, data)
        log_action(db, user, "UPDATE", f"Transaction #{tx_id}", f"{tx_type} ₹{amount} — {category}")
    return RedirectResponse("/ui/transactions", status_code=302)


@router.post("/transactions/{tx_id}/delete")
def delete_transaction(request: Request, tx_id: int, db: Session = Depends(get_db)):
    user = require_ui_user(request, db)
    if isinstance(user, RedirectResponse):
        return user
    if user.role != Role.admin:
        return RedirectResponse("/ui/transactions", status_code=302)
    tx = transaction_service.get_transaction_by_id(db, tx_id)
    if tx:
        log_action(db, user, "DELETE", f"Transaction #{tx_id}", f"{tx.type.value} ₹{tx.amount} — {tx.category}")
        transaction_service.delete_transaction(db, tx)
    return RedirectResponse("/ui/transactions", status_code=302)


# ---------- insights (viewer+) ----------

@router.get("/insights", response_class=HTMLResponse)
def insights_page(request: Request, db: Session = Depends(get_db)):
    user = require_ui_user(request, db)
    if isinstance(user, RedirectResponse):
        return user

    all_txs = db.query(Transaction).all()
    today = date.today()

    # Monthly spend per category (last 6 months)
    months = []
    for i in range(5, -1, -1):
        d = date(today.year, today.month, 1) - timedelta(days=i * 30)
        months.append((d.year, d.month))

    monthly_by_cat: dict[str, dict] = defaultdict(lambda: defaultdict(float))
    for tx in all_txs:
        if tx.type == TransactionType.expense:
            monthly_by_cat[tx.category][(tx.date.year, tx.date.month)] += tx.amount

    # Top 5 expense categories overall
    cat_totals = defaultdict(float)
    for tx in all_txs:
        if tx.type == TransactionType.expense:
            cat_totals[tx.category] += tx.amount
    top_cats = sorted(cat_totals.items(), key=lambda x: -x[1])[:5]

    # Income vs expense per month (last 6)
    monthly_trend = []
    for (yr, mo) in months:
        inc = sum(t.amount for t in all_txs if t.type == TransactionType.income and t.date.year == yr and t.date.month == mo)
        exp = sum(t.amount for t in all_txs if t.type == TransactionType.expense and t.date.year == yr and t.date.month == mo)
        monthly_trend.append({"label": f"{yr}-{mo:02d}", "income": round(inc, 2), "expenses": round(exp, 2)})

    # Biggest single transactions
    biggest = sorted(all_txs, key=lambda t: t.amount, reverse=True)[:5]

    # Savings rate this month
    this_month_inc = sum(t.amount for t in all_txs if t.type == TransactionType.income
                         and t.date.year == today.year and t.date.month == today.month)
    this_month_exp = sum(t.amount for t in all_txs if t.type == TransactionType.expense
                         and t.date.year == today.year and t.date.month == today.month)
    savings_rate = round((this_month_inc - this_month_exp) / this_month_inc * 100, 1) if this_month_inc else 0

    return templates.TemplateResponse("insights.html", {
        "request": request, "user": user, "active": "insights",
        "top_cats": top_cats,
        "monthly_trend": monthly_trend,
        "biggest": [tx_to_dict(t) for t in biggest],
        "savings_rate": savings_rate,
        "this_month_inc": round(this_month_inc, 2),
        "this_month_exp": round(this_month_exp, 2),
    })


# ---------- reports (analyst+) ----------

@router.get("/reports", response_class=HTMLResponse)
def reports_page(
    request: Request,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db),
):
    user = require_ui_user(request, db)
    if isinstance(user, RedirectResponse):
        return user
    if user.role == Role.viewer:
        return RedirectResponse("/ui/dashboard", status_code=302)

    # Default: current month
    today = date.today()
    if not start_date:
        start_date = date(today.year, today.month, 1)
    if not end_date:
        end_date = today

    txs = db.query(Transaction).filter(
        Transaction.date >= start_date, Transaction.date <= end_date
    ).all()

    # P&L by category
    pnl: dict[str, dict] = defaultdict(lambda: {"income": 0.0, "expense": 0.0})
    for tx in txs:
        pnl[tx.category][tx.type.value] += tx.amount
    pnl_rows = [
        {"category": cat, "income": round(v["income"], 2),
         "expense": round(v["expense"], 2),
         "net": round(v["income"] - v["expense"], 2)}
        for cat, v in sorted(pnl.items())
    ]

    total_income = sum(r["income"] for r in pnl_rows)
    total_expense = sum(r["expense"] for r in pnl_rows)

    # Daily spend (for sparkline)
    daily: dict[str, float] = defaultdict(float)
    for tx in txs:
        if tx.type == TransactionType.expense:
            daily[str(tx.date)] += tx.amount
    daily_data = [{"date": k, "amount": round(v, 2)} for k, v in sorted(daily.items())]

    # Compare with previous period
    delta = (end_date - start_date).days + 1
    prev_start = start_date - timedelta(days=delta)
    prev_end = start_date - timedelta(days=1)
    prev_txs = db.query(Transaction).filter(
        Transaction.date >= prev_start, Transaction.date <= prev_end
    ).all()
    prev_income = sum(t.amount for t in prev_txs if t.type == TransactionType.income)
    prev_expense = sum(t.amount for t in prev_txs if t.type == TransactionType.expense)

    return templates.TemplateResponse("reports.html", {
        "request": request, "user": user, "active": "reports",
        "start_date": start_date, "end_date": end_date,
        "pnl_rows": pnl_rows,
        "total_income": round(total_income, 2),
        "total_expense": round(total_expense, 2),
        "net": round(total_income - total_expense, 2),
        "daily_data": daily_data,
        "prev_income": round(prev_income, 2),
        "prev_expense": round(prev_expense, 2),
        "income_change": round(total_income - prev_income, 2),
        "expense_change": round(total_expense - prev_expense, 2),
    })


@router.get("/export/csv")
def export_csv(
    request: Request,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    tx_type: Optional[str] = None,
    db: Session = Depends(get_db),
):
    user = require_ui_user(request, db)
    if isinstance(user, RedirectResponse):
        return user
    if user.role == Role.viewer:
        return RedirectResponse("/ui/dashboard", status_code=302)

    tx_type_enum = TransactionType(tx_type) if tx_type in ("income", "expense") else None
    txs = transaction_service.get_transactions(db, None, tx_type_enum, None, start_date, end_date, 0, 9999)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "Date", "Type", "Category", "Amount", "Notes"])
    for tx in txs:
        writer.writerow([tx.id, tx.date, tx.type.value, tx.category, tx.amount, tx.notes or ""])

    output.seek(0)
    filename = f"transactions_{date.today()}.csv"
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode()),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


# ---------- budgets (admin only) ----------

@router.get("/budgets", response_class=HTMLResponse)
def budgets_page(request: Request, db: Session = Depends(get_db)):
    user = require_ui_user(request, db)
    if isinstance(user, RedirectResponse):
        return user
    if user.role != Role.admin:
        return RedirectResponse("/ui/dashboard", status_code=302)

    budgets = db.query(Budget).all()
    today = date.today()
    this_month_txs = db.query(Transaction).filter(
        Transaction.date >= date(today.year, today.month, 1)
    ).all()
    cat_spend = defaultdict(float)
    for t in this_month_txs:
        if t.type == TransactionType.expense:
            cat_spend[t.category] += t.amount

    budget_status = []
    for b in budgets:
        spent = round(cat_spend.get(b.category, 0), 2)
        pct = min(int(spent / b.monthly_limit * 100), 100)
        budget_status.append({
            "id": b.id, "category": b.category,
            "limit": b.monthly_limit, "spent": spent,
            "remaining": round(b.monthly_limit - spent, 2),
            "pct": pct, "over": spent > b.monthly_limit,
        })

    return templates.TemplateResponse("budgets.html", {
        "request": request, "user": user, "active": "budgets",
        "budgets": budget_status,
    })


@router.post("/budgets/create")
def create_budget(
    request: Request, category: str = Form(...),
    monthly_limit: float = Form(...), db: Session = Depends(get_db),
):
    user = require_ui_user(request, db)
    if isinstance(user, RedirectResponse):
        return user
    if user.role != Role.admin:
        return RedirectResponse("/ui/dashboard", status_code=302)
    existing = db.query(Budget).filter(Budget.category == category).first()
    if existing:
        existing.monthly_limit = monthly_limit
        existing.updated_at = datetime.utcnow()
    else:
        db.add(Budget(category=category, monthly_limit=monthly_limit, created_by=user.id))
    db.commit()
    log_action(db, user, "BUDGET", f"Category: {category}", f"Limit set to ₹{monthly_limit}")
    return RedirectResponse("/ui/budgets", status_code=302)


@router.post("/budgets/{budget_id}/delete")
def delete_budget(request: Request, budget_id: int, db: Session = Depends(get_db)):
    user = require_ui_user(request, db)
    if isinstance(user, RedirectResponse):
        return user
    if user.role != Role.admin:
        return RedirectResponse("/ui/dashboard", status_code=302)
    b = db.query(Budget).filter(Budget.id == budget_id).first()
    if b:
        db.delete(b)
        db.commit()
    return RedirectResponse("/ui/budgets", status_code=302)


# ---------- audit log (admin only) ----------

@router.get("/audit", response_class=HTMLResponse)
def audit_page(request: Request, db: Session = Depends(get_db)):
    user = require_ui_user(request, db)
    if isinstance(user, RedirectResponse):
        return user
    if user.role != Role.admin:
        return RedirectResponse("/ui/dashboard", status_code=302)
    logs = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(100).all()
    return templates.TemplateResponse("audit.html", {
        "request": request, "user": user, "active": "audit", "logs": logs,
    })


# ---------- users (admin only) ----------

@router.get("/users", response_class=HTMLResponse)
def users_page(request: Request, db: Session = Depends(get_db)):
    user = require_ui_user(request, db)
    if isinstance(user, RedirectResponse):
        return user
    if user.role != Role.admin:
        return RedirectResponse("/ui/dashboard", status_code=302)
    users = db.query(User).all()
    return templates.TemplateResponse("users.html", {
        "request": request, "user": user, "users": users, "active": "users",
    })


@router.post("/users/{user_id}/role")
def update_user_role(
    request: Request, user_id: int, role: str = Form(...), db: Session = Depends(get_db),
):
    current_user = require_ui_user(request, db)
    if isinstance(current_user, RedirectResponse):
        return current_user
    if current_user.role != Role.admin:
        return RedirectResponse("/ui/dashboard", status_code=302)
    target = db.query(User).filter(User.id == user_id).first()
    if target:
        old_role = target.role.value
        target.role = Role(role)
        db.commit()
        log_action(db, current_user, "ROLE_CHANGE", f"User: {target.username}", f"{old_role} → {role}")
    return RedirectResponse("/ui/users", status_code=302)


# ---------- root ----------

@router.get("/", response_class=HTMLResponse)
def ui_root():
    return RedirectResponse("/ui/dashboard", status_code=302)
