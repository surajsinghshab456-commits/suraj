"use client";

import React from "react";
import { AppShell } from "@/components/AppShell";
import { ApplicationsTable } from "@/components/features/ApplicationsTable";

export default function CustomerApplicationsPage() {
  return (
    <AppShell
      allowedRoles={["customer"]}
      title="My Loan Applications"
      subtitle="Track submission status, AI risk assessment, and officer review timeline"
    >
      <ApplicationsTable />
    </AppShell>
  );
}
