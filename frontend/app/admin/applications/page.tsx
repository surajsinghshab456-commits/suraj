"use client";

import React from "react";
import { AppShell } from "@/components/AppShell";
import { ApplicationsTable } from "@/components/features/ApplicationsTable";

export default function AdminApplicationsPage() {
  return (
    <AppShell
      allowedRoles={["admin"]}
      title="All Loan Applications"
      subtitle="Search, filter, sort, and inspect all borrower applications across the platform"
    >
      <ApplicationsTable />
    </AppShell>
  );
}
