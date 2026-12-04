from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.analytics.analytics_service import get_dashboard_charts, get_dashboard_summary
from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.models import User
from app.services.report_service import (
    REPORT_TYPES,
    export_csv,
    export_excel,
    export_pdf,
    gather_report_data,
)


router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/monthly")
def get_monthly_report(
    current_user: User = Depends(require_roles("admin", "loan_officer")),
    db: Session = Depends(get_db),
):
    title, summary, headers, rows, observations = gather_report_data(db, "monthly_applications")
    db.commit()
    return {
        "title": title,
        "summary": summary,
        "headers": headers,
        "rows": rows,
        "observations": observations,
    }


@router.get("/portfolio")
def get_portfolio_report(
    current_user: User = Depends(require_roles("admin", "loan_officer")),
    db: Session = Depends(get_db),
):
    title, summary, headers, rows, observations = gather_report_data(db, "portfolio_performance")
    charts = get_dashboard_charts(db)
    db.commit()
    return {
        "title": title,
        "summary": summary,
        "headers": headers,
        "rows": rows,
        "observations": observations,
        "charts": charts,
        "available_report_types": REPORT_TYPES,
    }


@router.get("/preview")
def preview_report(
    report_type: str = Query(default="monthly_applications"),
    customer_id: Optional[int] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role == "customer":
        report_type = "customer_statement"
        customer_id = current_user.id

    if report_type not in REPORT_TYPES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid report_type.")

    title, summary, headers, rows, observations = gather_report_data(
        db, report_type, customer_id=customer_id
    )
    db.commit()
    return {
        "title": title,
        "report_type": report_type,
        "summary": summary,
        "headers": headers,
        "rows": rows,
        "observations": observations,
    }


@router.get("/export")
def export_report(
    report_type: str = Query(default="monthly_applications"),
    format: str = Query(default="pdf"),
    customer_id: Optional[int] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role == "customer":
        report_type = "customer_statement"
        customer_id = current_user.id

    if report_type not in REPORT_TYPES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid report_type.")

    fmt = format.lower()
    if fmt not in ("pdf", "csv", "xlsx"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Format must be pdf, csv, or xlsx.")

    title, summary, headers, rows, observations = gather_report_data(
        db, report_type, customer_id=customer_id
    )
    charts = get_dashboard_charts(db)
    db.commit()

    filename = f"loanwise_{report_type}"
    if fmt == "csv":
        content = export_csv(headers, rows)
        return Response(
            content=content,
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{filename}.csv"'},
        )
    if fmt == "xlsx":
        content = export_excel(title, summary, headers, rows)
        return Response(
            content=content,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="{filename}.xlsx"'},
        )

    content = export_pdf(title, summary, headers, rows, observations, charts)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}.pdf"'},
    )
