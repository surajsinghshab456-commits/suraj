from __future__ import annotations

import csv
import io
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Tuple

import openpyxl
from openpyxl.styles import Font, PatternFill
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from app.analytics.analytics_service import get_dashboard_charts, get_dashboard_summary
from app.models import CreditRiskAssessment, Loan, LoanApplication, Repayment, User
from app.services.loan_service import refresh_overdue_statuses


REPORT_TYPES = {
    "monthly_applications": "Monthly Loan Application Report",
    "loan_approval": "Loan Approval Report",
    "rejection": "Loan Rejection Report",
    "credit_risk": "Credit Risk Assessment Report",
    "repayment": "Loan Repayment Report",
    "outstanding": "Outstanding Loan Portfolio Report",
    "customer_statement": "Customer Loan Statement",
    "portfolio_performance": "Portfolio Performance Report",
}


def gather_report_data(
    db: Session,
    report_type: str,
    *,
    customer_id: int | None = None,
) -> Tuple[str, Dict[str, Any], List[str], List[List[Any]], List[str]]:
    refresh_overdue_statuses(db)
    title = REPORT_TYPES.get(report_type, "LoanWise AI Financial Report")
    summary = get_dashboard_summary(db)
    charts = get_dashboard_charts(db)
    observations: List[str] = [ins["detail"] for ins in charts.get("insights", [])]

    headers: List[str] = []
    rows: List[List[Any]] = []

    if report_type == "monthly_applications":
        headers = ["App #", "Applicant", "Loan Type", "Requested ($)", "Score", "Status", "Submitted"]
        apps = db.query(LoanApplication).order_by(LoanApplication.created_at.desc()).all()
        for a in apps:
            rows.append([
                a.application_number,
                a.applicant_name,
                a.loan_type.title(),
                f"{float(a.requested_amount):,.2f}",
                a.credit_score,
                a.status.replace("_", " ").title(),
                a.created_at.strftime("%Y-%m-%d"),
            ])
    elif report_type == "loan_approval":
        headers = ["App #", "Applicant", "Loan Type", "Amount ($)", "Rate (%)", "Tenure (mo)", "Status"]
        apps = (
            db.query(LoanApplication)
            .filter(LoanApplication.status.in_(["approved", "disbursed", "closed"]))
            .order_by(LoanApplication.created_at.desc())
            .all()
        )
        for a in apps:
            rows.append([
                a.application_number,
                a.applicant_name,
                a.loan_type.title(),
                f"{float(a.requested_amount):,.2f}",
                f"{float(a.interest_rate):.2f}",
                a.requested_tenure_months,
                a.status.title(),
            ])
    elif report_type == "rejection":
        headers = ["App #", "Applicant", "Loan Type", "Requested ($)", "Score", "Income ($)", "Date"]
        apps = (
            db.query(LoanApplication)
            .filter(LoanApplication.status == "rejected")
            .order_by(LoanApplication.created_at.desc())
            .all()
        )
        for a in apps:
            rows.append([
                a.application_number,
                a.applicant_name,
                a.loan_type.title(),
                f"{float(a.requested_amount):,.2f}",
                a.credit_score,
                f"{float(a.monthly_income):,.2f}",
                a.created_at.strftime("%Y-%m-%d"),
            ])
    elif report_type == "credit_risk":
        headers = ["App #", "Applicant", "Default Prob", "Risk Category", "DTI", "LTI", "Model"]
        assessments = (
            db.query(CreditRiskAssessment)
            .order_by(CreditRiskAssessment.created_at.desc())
            .all()
        )
        for ra in assessments:
            app = ra.application
            rows.append([
                app.application_number if app else ra.application_id,
                app.applicant_name if app else "-",
                f"{ra.default_probability:.1%}",
                ra.risk_category.upper(),
                f"{float(ra.debt_to_income_ratio):.2%}",
                f"{float(ra.loan_to_income_ratio):.2f}x",
                ra.model_name,
            ])
    elif report_type == "repayment":
        headers = ["Receipt #", "Loan #", "Amount Paid ($)", "Principal ($)", "Interest ($)", "Method", "Date"]
        reps = db.query(Repayment).order_by(Repayment.payment_date.desc()).all()
        for r in reps:
            rows.append([
                r.receipt_number,
                r.loan.loan_number if r.loan else r.loan_id,
                f"{float(r.amount_paid):,.2f}",
                f"{float(r.principal_paid):,.2f}",
                f"{float(r.interest_paid):,.2f}",
                r.payment_method.replace("_", " ").title(),
                r.payment_date.strftime("%Y-%m-%d"),
            ])
    elif report_type == "outstanding":
        headers = ["Loan #", "Borrower", "Principal ($)", "Outstanding ($)", "EMI ($)", "Rate (%)", "Status"]
        loans = db.query(Loan).order_by(Loan.disbursed_at.desc()).all()
        for l in loans:
            rows.append([
                l.loan_number,
                l.customer.full_name if l.customer else l.customer_id,
                f"{float(l.principal_amount):,.2f}",
                f"{float(l.outstanding_principal):,.2f}",
                f"{float(l.monthly_emi):,.2f}",
                f"{float(l.interest_rate):.2f}",
                l.status.title(),
            ])
    elif report_type == "customer_statement":
        headers = ["Loan #", "Product", "Disbursed ($)", "Outstanding ($)", "EMI ($)", "Next Due", "Status"]
        q = db.query(Loan)
        if customer_id is not None:
            q = q.filter(Loan.customer_id == customer_id)
            cust = db.query(User).filter(User.id == customer_id).first()
            if cust:
                title = f"Customer Loan Statement - {cust.full_name}"
        loans = q.order_by(Loan.disbursed_at.desc()).all()
        for l in loans:
            rows.append([
                l.loan_number,
                l.loan_product.name if l.loan_product else "-",
                f"{float(l.principal_amount):,.2f}",
                f"{float(l.outstanding_principal):,.2f}",
                f"{float(l.monthly_emi):,.2f}",
                l.next_due_date.isoformat() if l.next_due_date else "Settled",
                l.status.title(),
            ])
    else:  # portfolio_performance
        headers = ["Month", "Disbursed ($)", "Principal Recovered ($)", "Outstanding Principal ($)"]
        for item in charts.get("financial_performance", []):
            rows.append([
                item["month"],
                f"{item['disbursed']:,.2f}",
                f"{item['principal_recovered']:,.2f}",
                f"{item['outstanding_principal']:,.2f}",
            ])

    return title, summary, headers, rows, observations


def export_csv(headers: List[str], rows: List[List[Any]]) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(headers)
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8")


def export_excel(title: str, summary: Dict[str, Any], headers: List[str], rows: List[List[Any]]) -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Report"

    ws.append(["LoanWise AI - Intelligent Loan Management & Credit Risk Platform"])
    ws["A1"].font = Font(size=14, bold=True, color="111827")
    ws.append([title, f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}"])
    ws.append([])
    ws.append(["Total Applications", summary["total_applications"], "Total Disbursed ($)", summary["total_loan_disbursed"]])
    ws.append(["Total Outstanding ($)", summary["total_outstanding_amount"], "Portfolio at Risk (%)", summary["portfolio_at_risk_percent"]])
    ws.append([])

    ws.append(headers)
    header_row = ws.max_row
    header_fill = PatternFill(start_color="111827", end_color="111827", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=header_row, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font

    for r in rows:
        ws.append(r)

    for col in ws.columns:
        max_len = max((len(str(c.value or "")) for c in col), default=10)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 36)

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def _draw_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#64748B"))
    canvas.drawString(
        doc.leftMargin,
        0.45 * inch,
        "LoanWise AI | Educational FinTech Simulation (Synthetic Data Only - Not Regulated Lending Advice)",
    )
    canvas.drawRightString(
        doc.pagesize[0] - doc.rightMargin,
        0.45 * inch,
        f"Page {doc.page}",
    )
    canvas.restoreState()


def export_pdf(
    title: str,
    summary: Dict[str, Any],
    headers: List[str],
    rows: List[List[Any]],
    observations: List[str],
    charts: Dict[str, Any],
) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=letter,
        leftMargin=0.55 * inch,
        rightMargin=0.55 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.75 * inch,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "LWTitle", parent=styles["Heading1"], fontSize=18, textColor=colors.HexColor("#111827"), spaceAfter=4
    )
    subtitle_style = ParagraphStyle(
        "LWSub", parent=styles["Normal"], fontSize=9.5, textColor=colors.HexColor("#475569"), spaceAfter=12
    )
    section_style = ParagraphStyle(
        "LWSection", parent=styles["Heading2"], fontSize=12, textColor=colors.HexColor("#2563EB"), spaceBefore=10, spaceAfter=6
    )

    elements: List[Any] = [
        Paragraph("LOANWISE AI", ParagraphStyle("Brand", parent=styles["Normal"], fontSize=9, textColor=colors.HexColor("#2563EB"), fontName="Helvetica-Bold")),
        Paragraph(title, title_style),
        Paragraph(f"Generated on {datetime.now(timezone.utc).strftime('%B %d, %Y at %H:%M UTC')}", subtitle_style),
        Paragraph("Financial Portfolio Summary", section_style),
    ]

    kpi_table_data = [
        ["Total Applications", str(summary["total_applications"]), "Approved / Disbursed", str(summary["approved_loans"])],
        ["Pending Review", str(summary["pending_applications"]), "Rejected", str(summary["rejected_applications"])],
        ["Total Disbursed", f"${summary['total_loan_disbursed']:,.2f}", "Total Outstanding", f"${summary['total_outstanding_amount']:,.2f}"],
        ["Average Loan Size", f"${summary['average_loan_amount']:,.2f}", "Portfolio at Risk", f"{summary['portfolio_at_risk_percent']}%"],
    ]
    kpi_table = Table(kpi_table_data, colWidths=[1.65 * inch, 1.85 * inch, 1.65 * inch, 1.85 * inch])
    kpi_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
                ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#111827")),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(kpi_table)
    elements.append(Spacer(1, 10))

    # Embedded chart of Loan Distribution by category
    dist = charts.get("loan_distribution", [])
    if dist:
        elements.append(Paragraph("Loan Volume Distribution by Category", section_style))
        drawing = Drawing(460, 140)
        bc = VerticalBarChart()
        bc.x = 45
        bc.y = 25
        bc.height = 95
        bc.width = 390
        bc.data = [[item["count"] for item in dist]]
        bc.categoryAxis.categoryNames = [item["loan_type"] for item in dist]
        bc.categoryAxis.labels.fontSize = 8
        bc.valueAxis.valueMin = 0
        bc.valueAxis.labels.fontSize = 8
        bc.bars[0].fillColor = colors.HexColor("#2563EB")
        drawing.add(bc)
        elements.append(drawing)

    elements.append(Paragraph("Detailed Records", section_style))
    display_rows = rows[:60] if rows else [["No records available for the selected report criteria."]]
    table_data = [headers] + display_rows if rows else display_rows
    col_count = len(headers) if headers else 1
    col_w = (7.2 * inch) / col_count
    data_table = Table(table_data, colWidths=[col_w] * col_count, repeatRows=1)
    data_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#111827")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.8),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elements.append(data_table)

    if observations:
        elements.append(Spacer(1, 10))
        elements.append(Paragraph("Key Financial Observations", section_style))
        for obs in observations:
            elements.append(Paragraph(f"• {obs}", styles["Normal"]))
            elements.append(Spacer(1, 3))

    doc.build(elements, onFirstPage=_draw_footer, onLaterPages=_draw_footer)
    return buf.getvalue()
