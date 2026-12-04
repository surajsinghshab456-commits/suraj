"use client";

import React from "react";
import { AppShell } from "@/components/AppShell";
import { DashboardView } from "@/components/features/DashboardView";

export default function OfficerDashboardPage() {
  return (
    <AppShell
      allowedRoles={["loan_officer"]}
      title="Loan Officer Dashboard"
      subtitle="Assigned underwriting pipeline, risk distribution, and decision-support analytics"
    >
      <DashboardView scopeLabel="Assigned Queue" />
    </AppShell>
  );
}
