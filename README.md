# Finance Tracker API

A Python backend for managing personal financial records, built with **FastAPI**, **SQLAlchemy**, and **SQLite**.

---

## Tech Stack

- **FastAPI** — REST API framework
- **SQLAlchemy 2.0** — ORM and database layer
- **SQLite** — local database (zero setup)
- **Pydantic v2** — request/response validation
- **python-jose + passlib** — JWT auth and password hashing

---

## Project Structure

```
finance-backend/
├── app/
│   ├── main.py              # App entry point, router registration
│   ├── database.py          # DB engine, session, Base
│   ├── models.py            # SQLAlchemy models (User, Transaction)
│   ├── schemas.py           # Pydantic schemas for I/O and validation
│   ├── auth.py              # JWT creation/decoding, password hashing
│   ├── dependencies.py      # Auth dependencies, role enforcement
│   ├── routers/
│   │   ├── auth.py          # /auth/register, /auth/login
│   │   ├── transactions.py  # CRUD for transactions
│   │   ├── summary.py       # Financial summary/analytics
│   │   └── users.py         # User management (admin only)
│   └── services/
│       ├── transaction_service.py  # Transaction business logic
│       └── summary_service.py      # Analytics/aggregation logic
├── seed.py                  # Seed script with sample data
├── requirements.txt
└── README.md
```

---

## Setup

```bash
cd finance-backend

# Create and activate a virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# (Optional) Seed the database with sample data
python seed.py

# Start the server
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`.  
Interactive docs: `http://localhost:8000/docs`

---

## Roles

| Role     | Permissions |
|----------|-------------|
| viewer   | View own transactions and summary |
| analyst  | View transactions with filters, access summary |
| admin    | Full CRUD on transactions, manage users and roles |

> Note: Each user only sees their own transactions. Admins manage their own records and can manage other users' roles.

---

## API Endpoints

### Auth
| Method | Path | Description |
|--------|------|-------------|
| POST | `/auth/register` | Register a new user |
| POST | `/auth/login` | Login and receive JWT token |

### Transactions
| Method | Path | Roles | Description |
|--------|------|-------|-------------|
| POST | `/transactions/` | admin | Create a transaction |
| GET | `/transactions/` | all | List transactions (with filters) |
| GET | `/transactions/{id}` | all | Get a single transaction |
| PATCH | `/transactions/{id}` | admin | Update a transaction |
| DELETE | `/transactions/{id}` | admin | Delete a transaction |

**Filter query params for GET /transactions/:**
- `tx_type` — `income` or `expense`
- `category` — partial match string
- `start_date` / `end_date` — ISO date format `YYYY-MM-DD`
- `skip` / `limit` — pagination

### Summary
| Method | Path | Roles | Description |
|--------|------|-------|-------------|
| GET | `/summary/` | all | Financial summary and analytics |

Summary response includes:
- Total income, expenses, balance
- Category-wise breakdown
- Monthly totals with per-month balance
- 5 most recent transactions

### Users
| Method | Path | Roles | Description |
|--------|------|-------|-------------|
| GET | `/users/me` | all | Get current user profile |
| GET | `/users/` | admin | List all users |
| PATCH | `/users/{id}/role` | admin | Update a user's role |

---

## Authentication

All protected endpoints require a Bearer token in the `Authorization` header:

```
Authorization: Bearer <your_token>
```

Get a token via `POST /auth/login` with `username` and `password` as form fields.

---

## Seed Data

Running `python seed.py` creates three users:

| Username | Password   | Role    |
|----------|------------|---------|
| admin    | admin123   | admin   |
| analyst  | analyst123 | analyst |
| viewer   | viewer123  | viewer  |

The admin account is seeded with 10 sample transactions across Jan–Mar 2024.

---

## Assumptions

- Each user manages their own transactions. There is no shared/global ledger.
- Admins can only create/edit/delete their own transactions (not other users').
- Role assignment is done at registration or by an admin via `PATCH /users/{id}/role`.
- Amounts must be positive floats; type (`income`/`expense`) determines the direction.
- The `SECRET_KEY` in `auth.py` should be replaced with a secure value in any real deployment.
