"use client";

import React from "react";
import { AppShell } from "@/components/AppShell";
import { ApplicationsTable } from "@/components/features/ApplicationsTable";

export default function OfficerApplicationsPage() {
  return (
    <AppShell
      allowedRoles={["loan_officer"]}
      title="Assigned Loan Applications"
      subtitle="Inspect borrower profiles, add review notes, and recommend underwriting actions"
    >
      <ApplicationsTable assignedToMe />
    </AppShell>
  );
}
