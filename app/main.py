from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse

from app.database import Base, engine
from app.routers import auth, transactions, summary, users, ui

# Create all tables on startup
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Finance Tracker API",
    description="A backend finance tracking system with role-based access control.",
    version="1.0.0",
)

app.include_router(ui.router)
app.include_router(auth.router)
app.include_router(transactions.router)
app.include_router(summary.router)
app.include_router(users.router)


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.get("/", tags=["Health"], include_in_schema=False)
def root():
    return RedirectResponse("/ui/login")
