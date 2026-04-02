"""
Seed script — dates relative to today so insights always show live data.
Usage: python seed.py
"""
from datetime import date, datetime, timedelta
from app.database import SessionLocal, Base, engine
from app.models import User, Transaction, Role, TransactionType, Budget, AuditLog
from app.auth import hash_password

Base.metadata.create_all(bind=engine)
db = SessionLocal()

db.query(AuditLog).delete()
db.query(Budget).delete()
db.query(Transaction).delete()
db.query(User).delete()
db.commit()

admin   = User(username="admin",   email="admin@example.com",   hashed_password=hash_password("admin123"),   role=Role.admin)
analyst = User(username="analyst", email="analyst@example.com", hashed_password=hash_password("analyst123"), role=Role.analyst)
viewer  = User(username="viewer",  email="viewer@example.com",  hashed_password=hash_password("viewer123"),  role=Role.viewer)
db.add_all([admin, analyst, viewer])
db.commit()
db.refresh(admin)

today = date.today()

def mo(months_ago, day):
    d = date(today.year, today.month, 1) - timedelta(days=months_ago * 30)
    return date(d.year, d.month, min(day, 28))

txs = [
    # 5 months ago
    Transaction(amount=72000, type=TransactionType.income,  category="Salary",       date=mo(5,1),  notes="Monthly salary",          user_id=admin.id),
    Transaction(amount=18000, type=TransactionType.expense, category="Rent",          date=mo(5,3),  notes="Apartment rent",          user_id=admin.id),
    Transaction(amount=4200,  type=TransactionType.expense, category="Groceries",     date=mo(5,7),  notes="Monthly groceries",       user_id=admin.id),
    Transaction(amount=1800,  type=TransactionType.expense, category="Utilities",     date=mo(5,10), notes="Electricity + water",     user_id=admin.id),
    Transaction(amount=999,   type=TransactionType.expense, category="Subscriptions", date=mo(5,12), notes="Netflix, Spotify, Prime", user_id=admin.id),
    Transaction(amount=8500,  type=TransactionType.income,  category="Freelance",     date=mo(5,18), notes="UI design project",       user_id=admin.id),
    Transaction(amount=2200,  type=TransactionType.expense, category="Dining",        date=mo(5,20), notes="Restaurants and cafes",   user_id=admin.id),
    Transaction(amount=3500,  type=TransactionType.expense, category="Shopping",      date=mo(5,25), notes="Clothing and accessories",user_id=admin.id),
    # 4 months ago
    Transaction(amount=72000, type=TransactionType.income,  category="Salary",        date=mo(4,1),  notes="Monthly salary",          user_id=admin.id),
    Transaction(amount=18000, type=TransactionType.expense, category="Rent",           date=mo(4,3),  notes="Apartment rent",          user_id=admin.id),
    Transaction(amount=3800,  type=TransactionType.expense, category="Groceries",      date=mo(4,8),  notes="Monthly groceries",       user_id=admin.id),
    Transaction(amount=1600,  type=TransactionType.expense, category="Utilities",      date=mo(4,11), notes="Electricity bill",        user_id=admin.id),
    Transaction(amount=12000, type=TransactionType.expense, category="Travel",         date=mo(4,14), notes="Goa weekend trip",        user_id=admin.id),
    Transaction(amount=5000,  type=TransactionType.income,  category="Bonus",          date=mo(4,15), notes="Performance bonus",       user_id=admin.id),
    Transaction(amount=1800,  type=TransactionType.expense, category="Dining",         date=mo(4,22), notes="Team outing",             user_id=admin.id),
    Transaction(amount=999,   type=TransactionType.expense, category="Subscriptions",  date=mo(4,25), notes="Annual subscriptions",    user_id=admin.id),
    Transaction(amount=2500,  type=TransactionType.income,  category="Freelance",      date=mo(4,27), notes="Logo design",             user_id=admin.id),
    # 3 months ago
    Transaction(amount=72000, type=TransactionType.income,  category="Salary",         date=mo(3,1),  notes="Monthly salary",          user_id=admin.id),
    Transaction(amount=18000, type=TransactionType.expense, category="Rent",            date=mo(3,3),  notes="Apartment rent",          user_id=admin.id),
    Transaction(amount=4500,  type=TransactionType.expense, category="Groceries",       date=mo(3,6),  notes="Monthly groceries",       user_id=admin.id),
    Transaction(amount=1700,  type=TransactionType.expense, category="Utilities",       date=mo(3,9),  notes="Electricity + internet",  user_id=admin.id),
    Transaction(amount=15000, type=TransactionType.expense, category="Healthcare",      date=mo(3,12), notes="Annual health checkup",   user_id=admin.id),
    Transaction(amount=10000, type=TransactionType.income,  category="Investment",      date=mo(3,15), notes="Mutual fund dividend",    user_id=admin.id),
    Transaction(amount=3200,  type=TransactionType.expense, category="Shopping",        date=mo(3,18), notes="Electronics",             user_id=admin.id),
    Transaction(amount=1500,  type=TransactionType.expense, category="Dining",          date=mo(3,24), notes="Restaurants",             user_id=admin.id),
    Transaction(amount=6000,  type=TransactionType.income,  category="Freelance",       date=mo(3,28), notes="Backend dev contract",    user_id=admin.id),
    # 2 months ago
    Transaction(amount=72000, type=TransactionType.income,  category="Salary",          date=mo(2,1),  notes="Monthly salary",          user_id=admin.id),
    Transaction(amount=18000, type=TransactionType.expense, category="Rent",             date=mo(2,3),  notes="Apartment rent",          user_id=admin.id),
    Transaction(amount=4100,  type=TransactionType.expense, category="Groceries",        date=mo(2,7),  notes="Monthly groceries",       user_id=admin.id),
    Transaction(amount=1900,  type=TransactionType.expense, category="Utilities",        date=mo(2,10), notes="Electricity + water",     user_id=admin.id),
    Transaction(amount=25000, type=TransactionType.expense, category="Shopping",         date=mo(2,13), notes="New laptop",              user_id=admin.id),
    Transaction(amount=999,   type=TransactionType.expense, category="Subscriptions",    date=mo(2,15), notes="Monthly subscriptions",   user_id=admin.id),
    Transaction(amount=8000,  type=TransactionType.income,  category="Freelance",        date=mo(2,20), notes="Mobile app project",      user_id=admin.id),
    Transaction(amount=2800,  type=TransactionType.expense, category="Dining",           date=mo(2,25), notes="Client dinners",          user_id=admin.id),
    Transaction(amount=18000, type=TransactionType.expense, category="Travel",           date=mo(2,27), notes="Mumbai business trip",    user_id=admin.id),
    # 1 month ago
    Transaction(amount=72000, type=TransactionType.income,  category="Salary",           date=mo(1,1),  notes="Monthly salary",          user_id=admin.id),
    Transaction(amount=18000, type=TransactionType.expense, category="Rent",              date=mo(1,3),  notes="Apartment rent",          user_id=admin.id),
    Transaction(amount=3900,  type=TransactionType.expense, category="Groceries",         date=mo(1,6),  notes="Monthly groceries",       user_id=admin.id),
    Transaction(amount=1650,  type=TransactionType.expense, category="Utilities",         date=mo(1,9),  notes="Electricity bill",        user_id=admin.id),
    Transaction(amount=15000, type=TransactionType.income,  category="Bonus",             date=mo(1,10), notes="Q1 performance bonus",    user_id=admin.id),
    Transaction(amount=4500,  type=TransactionType.expense, category="Shopping",          date=mo(1,14), notes="Clothes and shoes",       user_id=admin.id),
    Transaction(amount=999,   type=TransactionType.expense, category="Subscriptions",     date=mo(1,16), notes="Monthly subscriptions",   user_id=admin.id),
    Transaction(amount=3200,  type=TransactionType.expense, category="Dining",            date=mo(1,20), notes="Restaurants",             user_id=admin.id),
    Transaction(amount=9500,  type=TransactionType.income,  category="Freelance",         date=mo(1,24), notes="React dashboard project", user_id=admin.id),
    Transaction(amount=2200,  type=TransactionType.expense, category="Healthcare",        date=mo(1,27), notes="Dental checkup",          user_id=admin.id),
    # This month
    Transaction(amount=72000, type=TransactionType.income,  category="Salary",            date=mo(0,1),  notes="Monthly salary",          user_id=admin.id),
    Transaction(amount=18000, type=TransactionType.expense, category="Rent",               date=mo(0,3),  notes="Apartment rent",          user_id=admin.id),
    Transaction(amount=3600,  type=TransactionType.expense, category="Groceries",          date=mo(0,5),  notes="Monthly groceries",       user_id=admin.id),
    Transaction(amount=1750,  type=TransactionType.expense, category="Utilities",          date=mo(0,8),  notes="Electricity + water",     user_id=admin.id),
    Transaction(amount=999,   type=TransactionType.expense, category="Subscriptions",      date=mo(0,10), notes="Monthly subscriptions",   user_id=admin.id),
    Transaction(amount=5000,  type=TransactionType.income,  category="Freelance",          date=mo(0,12), notes="API integration work",    user_id=admin.id),
    Transaction(amount=1800,  type=TransactionType.expense, category="Dining",             date=mo(0,15), notes="Team lunch",              user_id=admin.id),
    Transaction(amount=8500,  type=TransactionType.expense, category="Shopping",           date=mo(0,18), notes="Home appliances",         user_id=admin.id),
]
db.add_all(txs)
db.commit()

budgets = [
    Budget(category="Rent",          monthly_limit=20000, created_by=admin.id),
    Budget(category="Groceries",     monthly_limit=5000,  created_by=admin.id),
    Budget(category="Utilities",     monthly_limit=2500,  created_by=admin.id),
    Budget(category="Dining",        monthly_limit=2000,  created_by=admin.id),
    Budget(category="Travel",        monthly_limit=15000, created_by=admin.id),
    Budget(category="Subscriptions", monthly_limit=1500,  created_by=admin.id),
    Budget(category="Healthcare",    monthly_limit=5000,  created_by=admin.id),
    Budget(category="Shopping",      monthly_limit=8000,  created_by=admin.id),
]
db.add_all(budgets)
db.commit()

now = datetime.utcnow()
audit_entries = [
    AuditLog(user_id=admin.id, username="admin", action="CREATE",      target="Transaction #1",      detail="income 72000 — Salary",           timestamp=now - timedelta(days=150)),
    AuditLog(user_id=admin.id, username="admin", action="BUDGET",      target="Category: Rent",      detail="Limit set to 20000",              timestamp=now - timedelta(days=148)),
    AuditLog(user_id=admin.id, username="admin", action="BUDGET",      target="Category: Groceries", detail="Limit set to 5000",               timestamp=now - timedelta(days=148)),
    AuditLog(user_id=admin.id, username="admin", action="ROLE_CHANGE", target="User: analyst",       detail="viewer to analyst",               timestamp=now - timedelta(days=140)),
    AuditLog(user_id=admin.id, username="admin", action="CREATE",      target="Transaction #9",      detail="income 72000 — Salary",           timestamp=now - timedelta(days=120)),
    AuditLog(user_id=admin.id, username="admin", action="UPDATE",      target="Transaction #12",     detail="expense 12000 — Travel",          timestamp=now - timedelta(days=115)),
    AuditLog(user_id=admin.id, username="admin", action="BUDGET",      target="Category: Shopping",  detail="Limit set to 8000",               timestamp=now - timedelta(days=100)),
    AuditLog(user_id=admin.id, username="admin", action="CREATE",      target="Transaction #18",     detail="income 72000 — Salary",           timestamp=now - timedelta(days=90)),
    AuditLog(user_id=admin.id, username="admin", action="DELETE",      target="Transaction #99",     detail="expense 500 — Miscellaneous",     timestamp=now - timedelta(days=85)),
    AuditLog(user_id=admin.id, username="admin", action="CREATE",      target="Transaction #27",     detail="income 72000 — Salary",           timestamp=now - timedelta(days=60)),
    AuditLog(user_id=admin.id, username="admin", action="BUDGET",      target="Category: Travel",    detail="Limit set to 15000",              timestamp=now - timedelta(days=55)),
    AuditLog(user_id=admin.id, username="admin", action="ROLE_CHANGE", target="User: viewer",        detail="analyst to viewer",               timestamp=now - timedelta(days=40)),
    AuditLog(user_id=admin.id, username="admin", action="UPDATE",      target="Transaction #30",     detail="expense 18000 — Travel",          timestamp=now - timedelta(days=30)),
    AuditLog(user_id=admin.id, username="admin", action="CREATE",      target="Transaction #36",     detail="income 72000 — Salary",           timestamp=now - timedelta(days=30)),
    AuditLog(user_id=admin.id, username="admin", action="BUDGET",      target="Category: Healthcare",detail="Limit set to 5000",               timestamp=now - timedelta(days=20)),
    AuditLog(user_id=admin.id, username="admin", action="CREATE",      target="Transaction #45",     detail="income 72000 — Salary",           timestamp=now - timedelta(days=2)),
]
db.add_all(audit_entries)
db.commit()
db.close()

print("Seed complete.")
print(f"  {len(txs)} transactions | {len(budgets)} budgets | {len(audit_entries)} audit entries")
print("  admin/admin123  analyst/analyst123  viewer/viewer123")
