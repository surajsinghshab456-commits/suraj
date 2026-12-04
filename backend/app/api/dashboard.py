from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.analytics.analytics_service import get_dashboard_charts, get_dashboard_summary
from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import User


router = APIRouter(prefix="/dashboard", tags=["Dashboard & Analytics"])


@router.get("/summary")
def dashboard_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = get_dashboard_summary(db, user_id=current_user.id, role=current_user.role)
    db.commit()
    return data


@router.get("/charts")
def dashboard_charts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = get_dashboard_charts(db, user_id=current_user.id, role=current_user.role)
    db.commit()
    return data
