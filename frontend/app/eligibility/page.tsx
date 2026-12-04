"use client";

import React from "react";
import { AppShell } from "@/components/AppShell";
import { EligibilityAnalyzerView } from "@/components/features/EligibilityAnalyzerView";

export default function EligibilityPage() {
  return (
    <AppShell
      title="Loan Eligibility & Risk Analyzer"
      subtitle="Compute debt-to-income ratio, post-EMI monthly surplus, and indicative ML credit risk"
    >
      <EligibilityAnalyzerView />
    </AppShell>
  );
}
