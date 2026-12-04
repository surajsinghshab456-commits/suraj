from __future__ import annotations

from collections import defaultdict
from datetime import date
from decimal import Decimal
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.models import CreditRiskAssessment, Loan, LoanApplication, Repayment, RepaymentSchedule
from app.services.loan_service import refresh_overdue_statuses


def get_dashboard_summary(db: Session, *, user_id: int | None = None, role: str = "admin") -> Dict[str, Any]:
    refresh_overdue_statuses(db)

    app_q = db.query(LoanApplication)
    loan_q = db.query(Loan)

    if role == "customer" and user_id is not None:
        app_q = app_q.filter(LoanApplication.customer_id == user_id)
        loan_q = loan_q.filter(Loan.customer_id == user_id)
    elif role == "loan_officer" and user_id is not None:
        app_q = app_q.filter(LoanApplication.assigned_officer_id == user_id)

    apps = app_q.all()
    loans = loan_q.all()

    total_applications = len(apps)
    approved_loans = sum(1 for a in apps if a.status in ("approved", "disbursed", "closed"))
    pending_applications = sum(1 for a in apps if a.status in ("submitted", "under_review", "documents_required"))
    rejected_applications = sum(1 for a in apps if a.status == "rejected")

    total_loan_disbursed = sum((Decimal(l.principal_amount) for l in loans), Decimal("0.00"))
    total_outstanding_amount = sum(
        (Decimal(l.outstanding_principal) for l in loans if l.status != "closed"), Decimal("0.00")
    )

    if loans:
        avg_loan_amount = total_loan_disbursed / Decimal(len(loans))
    elif apps:
        avg_loan_amount = sum((Decimal(a.requested_amount) for a in apps), Decimal("0.00")) / Decimal(len(apps))
    else:
        avg_loan_amount = Decimal("0.00")

    # Portfolio at Risk (PAR): outstanding principal of loans that have at least one overdue installment
    loan_ids = [l.id for l in loans if l.status == "active"]
    overdue_loan_ids = set()
    if loan_ids:
        overdue_rows = (
            db.query(RepaymentSchedule.loan_id)
            .filter(
                RepaymentSchedule.loan_id.in_(loan_ids),
                RepaymentSchedule.status == "overdue",
            )
            .distinct()
            .all()
        )
        overdue_loan_ids = {r[0] for r in overdue_rows}

    par_principal = sum(
        (Decimal(l.outstanding_principal) for l in loans if l.id in overdue_loan_ids),
        Decimal("0.00"),
    )
    portfolio_at_risk_pct = (
        round(float(par_principal / total_outstanding_amount * Decimal("100")), 2)
        if total_outstanding_amount > 0
        else 0.0
    )

    return {
        "total_applications": total_applications,
        "approved_loans": approved_loans,
        "pending_applications": pending_applications,
        "rejected_applications": rejected_applications,
        "total_loan_disbursed": round(float(total_loan_disbursed), 2),
        "total_outstanding_amount": round(float(total_outstanding_amount), 2),
        "average_loan_amount": round(float(avg_loan_amount), 2),
        "portfolio_at_risk_amount": round(float(par_principal), 2),
        "portfolio_at_risk_percent": portfolio_at_risk_pct,
        "active_loans_count": sum(1 for l in loans if l.status == "active"),
        "overdue_loans_count": len(overdue_loan_ids),
    }


def get_dashboard_charts(db: Session, *, user_id: int | None = None, role: str = "admin") -> Dict[str, Any]:
    refresh_overdue_statuses(db)

    app_q = db.query(LoanApplication)
    loan_q = db.query(Loan)
    if role == "customer" and user_id is not None:
        app_q = app_q.filter(LoanApplication.customer_id == user_id)
        loan_q = loan_q.filter(Loan.customer_id == user_id)
    elif role == "loan_officer" and user_id is not None:
        app_q = app_q.filter(LoanApplication.assigned_officer_id == user_id)

    apps = app_q.order_by(LoanApplication.created_at.asc()).all()
    loans = loan_q.all()
    loan_ids = [l.id for l in loans]

    # A. Monthly Application Trends (approved vs rejected vs total)
    trend_buckets: Dict[str, Dict[str, int]] = defaultdict(
        lambda: {"total": 0, "approved": 0, "rejected": 0, "pending": 0}
    )
    for app in apps:
        key = app.created_at.strftime("%Y-%m")
        trend_buckets[key]["total"] += 1
        if app.status in ("approved", "disbursed", "closed"):
            trend_buckets[key]["approved"] += 1
        elif app.status == "rejected":
            trend_buckets[key]["rejected"] += 1
        else:
            trend_buckets[key]["pending"] += 1

    application_trends = [
        {"month": m, **vals} for m, vals in sorted(trend_buckets.items())
    ]

    # B. Loan Distribution by type
    type_counts: Dict[str, Dict[str, Any]] = defaultdict(lambda: {"count": 0, "amount": 0.0})
    for app in apps:
        t = app.loan_type
        type_counts[t]["count"] += 1
        type_counts[t]["amount"] = round(type_counts[t]["amount"] + float(app.requested_amount), 2)

    loan_distribution = [
        {"loan_type": t.title(), "count": v["count"], "amount": v["amount"]}
        for t, v in sorted(type_counts.items())
    ]

    # C. Loan Approval Analysis
    total_apps = len(apps) or 1
    approved_cnt = sum(1 for a in apps if a.status in ("approved", "disbursed", "closed"))
    rejected_cnt = sum(1 for a in apps if a.status == "rejected")
    pending_cnt = sum(1 for a in apps if a.status in ("submitted", "under_review", "documents_required"))

    approval_analysis = [
        {"status": "Approved", "count": approved_cnt, "percentage": round(approved_cnt / total_apps * 100, 1)},
        {"status": "Pending", "count": pending_cnt, "percentage": round(pending_cnt / total_apps * 100, 1)},
        {"status": "Rejected", "count": rejected_cnt, "percentage": round(rejected_cnt / total_apps * 100, 1)},
    ]

    # D. Repayment Analytics (monthly repayments, outstanding, overdue)
    repayments = (
        db.query(Repayment)
        .filter(Repayment.loan_id.in_(loan_ids))
        .all()
        if loan_ids
        else []
    )
    schedules = (
        db.query(RepaymentSchedule)
        .filter(RepaymentSchedule.loan_id.in_(loan_ids))
        .all()
        if loan_ids
        else []
    )

    repay_monthly: Dict[str, Dict[str, float]] = defaultdict(
        lambda: {"repaid": 0.0, "overdue": 0.0, "scheduled": 0.0}
    )
    for rep in repayments:
        m = rep.payment_date.strftime("%Y-%m")
        repay_monthly[m]["repaid"] = round(repay_monthly[m]["repaid"] + float(rep.amount_paid), 2)

    today = date.today()
    for sched in schedules:
        m = sched.due_date.strftime("%Y-%m")
        repay_monthly[m]["scheduled"] = round(repay_monthly[m]["scheduled"] + float(sched.emi_amount), 2)
        if sched.status == "overdue" or (sched.due_date < today and sched.status != "paid"):
            due_left = max(0.0, float(sched.emi_amount) - float(sched.paid_amount))
            repay_monthly[m]["overdue"] = round(repay_monthly[m]["overdue"] + due_left, 2)

    # Keep recent/active 8 months window around activity
    sorted_repay_months = sorted(repay_monthly.keys())
    if len(sorted_repay_months) > 10:
        sorted_repay_months = sorted_repay_months[:10]
    repayment_analytics = [
        {"month": m, **repay_monthly[m]} for m in sorted_repay_months
    ]

    # E. Risk Distribution (latest assessment per application)
    app_ids = [a.id for a in apps]
    risk_counts = {"low": 0, "medium": 0, "high": 0}
    if app_ids:
        assessments = (
            db.query(CreditRiskAssessment)
            .filter(CreditRiskAssessment.application_id.in_(app_ids))
            .order_by(CreditRiskAssessment.created_at.desc())
            .all()
        )
        seen_apps = set()
        for ra in assessments:
            if ra.application_id not in seen_apps:
                seen_apps.add(ra.application_id)
                if ra.risk_category in risk_counts:
                    risk_counts[ra.risk_category] += 1

    risk_distribution = [
        {"category": "Low Risk", "key": "low", "count": risk_counts["low"]},
        {"category": "Medium Risk", "key": "medium", "count": risk_counts["medium"]},
        {"category": "High Risk", "key": "high", "count": risk_counts["high"]},
    ]

    # F. Monthly Financial Performance (disbursement, principal recovered, outstanding principal)
    perf_buckets: Dict[str, Dict[str, float]] = defaultdict(
        lambda: {"disbursed": 0.0, "principal_recovered": 0.0, "outstanding_principal": 0.0}
    )
    for loan in loans:
        m = loan.disbursed_at.strftime("%Y-%m")
        perf_buckets[m]["disbursed"] = round(perf_buckets[m]["disbursed"] + float(loan.principal_amount), 2)

    for rep in repayments:
        m = rep.payment_date.strftime("%Y-%m")
        perf_buckets[m]["principal_recovered"] = round(
            perf_buckets[m]["principal_recovered"] + float(rep.principal_paid), 2
        )

    cumulative_disb = 0.0
    cumulative_rec = 0.0
    financial_performance: List[Dict[str, Any]] = []
    for m in sorted(perf_buckets.keys()):
        cumulative_disb += perf_buckets[m]["disbursed"]
        cumulative_rec += perf_buckets[m]["principal_recovered"]
        financial_performance.append(
            {
                "month": m,
                "disbursed": perf_buckets[m]["disbursed"],
                "principal_recovered": perf_buckets[m]["principal_recovered"],
                "outstanding_principal": round(max(0.0, cumulative_disb - cumulative_rec), 2),
            }
        )

    insights = generate_portfolio_insights(db, apps, loans, risk_counts)

    return {
        "application_trends": application_trends,
        "loan_distribution": loan_distribution,
        "approval_analysis": approval_analysis,
        "repayment_analytics": repayment_analytics,
        "risk_distribution": risk_distribution,
        "financial_performance": financial_performance,
        "insights": insights,
    }


def generate_portfolio_insights(
    db: Session,
    apps: List[LoanApplication],
    loans: List[Loan],
    risk_counts: Dict[str, int],
) -> List[Dict[str, str]]:
    insights: List[Dict[str, str]] = []
    total_apps = len(apps)
    if total_apps == 0:
        return [
            {
                "title": "No Portfolio Activity Yet",
                "severity": "info",
                "detail": "Submit or seed loan applications to compute portfolio-level trends and risk insights.",
            }
        ]

    # Concentration
    by_type: Dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))
    total_req = Decimal("0.00")
    for app in apps:
        by_type[app.loan_type] += Decimal(app.requested_amount)
        total_req += Decimal(app.requested_amount)
    if total_req > 0 and by_type:
        top_type, top_amt = max(by_type.items(), key=lambda kv: kv[1])
        share = float(top_amt / total_req * Decimal("100"))
        insights.append(
            {
                "title": "Portfolio Concentration",
                "severity": "warning" if share > 45 else "info",
                "detail": f"{top_type.title()} loans represent {share:.1f}% (${float(top_amt):,.2f}) of total requested volume.",
            }
        )

    # High-risk segment share
    assessed_total = sum(risk_counts.values())
    if assessed_total > 0:
        high_share = risk_counts["high"] / assessed_total * 100
        insights.append(
            {
                "title": "Credit Risk Segment Exposure",
                "severity": "danger" if high_share > 30 else "info",
                "detail": (
                    f"{risk_counts['high']} of {assessed_total} assessed applications ({high_share:.1f}%) "
                    "fall into the High Risk educational segment (>50% estimated default probability)."
                ),
            }
        )

    # Repayment performance
    if loans:
        active_loans = [l for l in loans if l.status == "active"]
        loan_ids = [l.id for l in active_loans]
        overdue_cnt = (
            db.query(RepaymentSchedule)
            .filter(RepaymentSchedule.loan_id.in_(loan_ids), RepaymentSchedule.status == "overdue")
            .count()
            if loan_ids
            else 0
        )
        total_disbursed = sum(float(l.principal_amount) for l in loans)
        total_outstanding = sum(float(l.outstanding_principal) for l in loans)
        recovered = max(0.0, total_disbursed - total_outstanding)
        rec_rate = (recovered / total_disbursed * 100) if total_disbursed > 0 else 0.0
        insights.append(
            {
                "title": "Repayment & Recovery Performance",
                "severity": "warning" if overdue_cnt > 0 else "success",
                "detail": (
                    f"${recovered:,.2f} principal recovered ({rec_rate:.1f}% of ${total_disbursed:,.2f} disbursed). "
                    f"Currently {overdue_cnt} overdue installment(s) across {len(active_loans)} active loans."
                ),
            }
        )

    # Approval rate
    approved = sum(1 for a in apps if a.status in ("approved", "disbursed", "closed"))
    decided = approved + sum(1 for a in apps if a.status == "rejected")
    if decided > 0:
        rate = approved / decided * 100
        insights.append(
            {
                "title": "Underwriting Decision Rate",
                "severity": "info",
                "detail": f"Approval rate across {decided} decided applications is {rate:.1f}% ({approved} approved/disbursed).",
            }
        )

    return insights
