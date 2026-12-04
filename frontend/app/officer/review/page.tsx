"use client";

import React from "react";
import { AppShell } from "@/components/AppShell";
import { ApplicationsTable } from "@/components/features/ApplicationsTable";

export default function OfficerReviewPage() {
  return (
    <AppShell
      allowedRoles={["loan_officer"]}
      title="Application Review Workbench"
      subtitle="Applications currently under review or awaiting verification"
    >
      <ApplicationsTable defaultStatus="under_review" />
    </AppShell>
  );
}
