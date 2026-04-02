from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Role, TransactionType, User
from app.schemas import TransactionCreate, TransactionOut, TransactionUpdate
from app.dependencies import get_current_user, require_role
from app.services import transaction_service

router = APIRouter(prefix="/transactions", tags=["Transactions"])


@router.post("/", response_model=TransactionOut, status_code=status.HTTP_201_CREATED)
def create(
    data: TransactionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(Role.admin)),
):
    return transaction_service.create_transaction(db, data, current_user.id)


@router.get("/", response_model=list[TransactionOut])
def list_transactions(
    tx_type: Optional[TransactionType] = Query(None),
    category: Optional[str] = Query(None),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(Role.viewer, Role.analyst, Role.admin)),
):
    return transaction_service.get_transactions(
        db, current_user.id, tx_type, category, start_date, end_date, skip, limit
    )


@router.get("/{tx_id}", response_model=TransactionOut)
def get_one(
    tx_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(Role.viewer, Role.analyst, Role.admin)),
):
    tx = transaction_service.get_transaction_by_id(db, tx_id, current_user.id)
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return tx


@router.patch("/{tx_id}", response_model=TransactionOut)
def update(
    tx_id: int,
    data: TransactionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(Role.admin)),
):
    tx = transaction_service.get_transaction_by_id(db, tx_id, current_user.id)
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return transaction_service.update_transaction(db, tx, data)


@router.delete("/{tx_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete(
    tx_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(Role.admin)),
):
    tx = transaction_service.get_transaction_by_id(db, tx_id, current_user.id)
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction not found")
    transaction_service.delete_transaction(db, tx)
