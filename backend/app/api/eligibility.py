from __future__ import annotations

from fastapi import APIRouter

from app.schemas.schemas import EligibilityCheckRequest, EligibilityCheckResponse
from app.services.eligibility_service import analyze_eligibility


router = APIRouter(prefix="/eligibility", tags=["Loan Eligibility"])


@router.post("/check", response_model=EligibilityCheckResponse)
def check_eligibility(payload: EligibilityCheckRequest):
    return analyze_eligibility(payload)
