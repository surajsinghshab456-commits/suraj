"use client";

import React from "react";
import { AppShell } from "@/components/AppShell";
import { EMICalculatorView } from "@/components/features/EMICalculatorView";

export default function CustomerEMICalculatorPage() {
  return (
    <AppShell
      title="EMI Calculator & Amortization"
      subtitle="Calculate monthly EMIs, total interest, and installment schedules using live product presets"
    >
      <EMICalculatorView />
    </AppShell>
  );
}
