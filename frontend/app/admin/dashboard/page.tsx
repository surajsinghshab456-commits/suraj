"use client";

import React from "react";
import { AppShell } from "@/components/AppShell";
import { DashboardView } from "@/components/features/DashboardView";

export default function AdminDashboardPage() {
  return (
    <AppShell
      allowedRoles={["admin"]}
      title="Executive Portfolio Dashboard"
      subtitle="Real-time loan origination, credit risk exposure, and repayment performance"
    >
      <DashboardView scopeLabel="Enterprise" />
    </AppShell>
  );
}
