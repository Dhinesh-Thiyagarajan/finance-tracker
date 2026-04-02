from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Role, User
from app.schemas import SummaryOut
from app.dependencies import require_role
from app.services import summary_service

router = APIRouter(prefix="/summary", tags=["Summary"])


@router.get("/", response_model=SummaryOut)
def get_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(Role.viewer, Role.analyst, Role.admin)),
):
    return summary_service.get_summary(db, current_user.id)
