"use client";

import React from "react";
import { AppShell } from "@/components/AppShell";
import { EligibilityAnalyzerView } from "@/components/features/EligibilityAnalyzerView";

export default function OfficerRiskAssessmentPage() {
  return (
    <AppShell
      allowedRoles={["loan_officer", "admin"]}
      title="AI Credit Risk & Affordability Workbench"
      subtitle="Run interactive default probability estimates and factor explainability for borrower profiles"
    >
      <EligibilityAnalyzerView />
    </AppShell>
  );
}
