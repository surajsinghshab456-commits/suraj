"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, Calculator, FilePlus2, Wallet } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/hooks/useAuth";
import { api } from "@/services/api";
import { formatCurrency, formatDate, formatLabel } from "@/lib/utils";
import type { DashboardSummary, Loan, LoanApplication, PaginatedApplications } from "@/types";
import {
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  EmptyState,
  Skeleton,
  StatusBadge,
} from "@/components/ui/primitives";

export default function CustomerDashboardPage() {
  const { user } = useAuth();
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [apps, setApps] = useState<LoanApplication[]>([]);
  const [loans, setLoans] = useState<Loan[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      api.get<DashboardSummary>("/dashboard/summary"),
      api.get<PaginatedApplications>("/applications?page=1&page_size=5"),
      api.get<Loan[]>("/loans"),
    ])
      .then(([sum, appRes, loanRes]) => {
        setSummary(sum);
        setApps(appRes.items);
        setLoans(loanRes);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  return (
    <AppShell
      allowedRoles={["customer"]}
      title={`Welcome, ${user?.full_name || "Borrower"}`}
      subtitle="Track your loan applications, repayment schedules, and financial readiness"
    >
      {loading ? (
        <div className="space-y-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-4">
            <Skeleton className="h-24" />
            <Skeleton className="h-24" />
            <Skeleton className="h-24" />
            <Skeleton className="h-24" />
          </div>
          <Skeleton className="h-64 w-full" />
        </div>
      ) : (
        <div className="space-y-6">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Card>
              <CardContent className="p-5">
                <p className="text-xs text-muted-foreground">My Applications</p>
                <p className="mt-1 font-mono text-2xl font-bold">{summary?.total_applications ?? 0}</p>
                <p className="mt-1 text-[11px] text-muted-foreground">
                  {summary?.pending_applications ?? 0} pending review
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-5">
                <p className="text-xs text-muted-foreground">Active Loans</p>
                <p className="mt-1 font-mono text-2xl font-bold text-[#2563EB]">
                  {summary?.active_loans_count ?? 0}
                </p>
                <p className="mt-1 text-[11px] text-muted-foreground">
                  {summary?.overdue_loans_count ?? 0} with overdue installment
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-5">
                <p className="text-xs text-muted-foreground">Total Borrowed</p>
                <p className="mt-1 font-mono text-2xl font-bold">
                  {formatCurrency(summary?.total_loan_disbursed)}
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-5">
                <p className="text-xs text-muted-foreground">Outstanding Principal</p>
                <p className="mt-1 font-mono text-2xl font-bold text-amber-600">
                  {formatCurrency(summary?.total_outstanding_amount)}
                </p>
              </CardContent>
            </Card>
          </div>

          <div className="flex flex-wrap gap-3">
            <Link href="/customer/apply">
              <Button variant="secondary">
                <FilePlus2 className="h-4 w-4" /> Apply for a Loan
              </Button>
            </Link>
            <Link href="/customer/emi-calculator">
              <Button variant="outline">
                <Calculator className="h-4 w-4" /> EMI Calculator
              </Button>
            </Link>
            <Link href="/eligibility">
              <Button variant="outline">Check Loan Eligibility</Button>
            </Link>
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between">
                <div>
                  <CardTitle>Recent Applications</CardTitle>
                  <CardDescription>Latest status updates</CardDescription>
                </div>
                <Link href="/customer/applications" className="text-xs font-medium text-[#2563EB] hover:underline">
                  View all
                </Link>
              </CardHeader>
              <CardContent>
                {apps.length === 0 ? (
                  <EmptyState
                    title="No applications yet"
                    description="Submit your first synthetic loan application to see AI risk insights and tracking."
                  />
                ) : (
                  <div className="space-y-2.5">
                    {apps.map((a) => (
                      <Link
                        key={a.id}
                        href={`/applications/${a.id}`}
                        className="flex items-center justify-between rounded-xl border border-border p-3 text-xs hover:bg-muted/40"
                      >
                        <div>
                          <p className="font-mono font-semibold text-[#2563EB]">{a.application_number}</p>
                          <p className="text-muted-foreground">
                            {formatLabel(a.loan_type)} • {formatCurrency(a.requested_amount)}
                          </p>
                        </div>
                        <StatusBadge status={a.status} />
                      </Link>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between">
                <div>
                  <CardTitle>Active &amp; Past Loans</CardTitle>
                  <CardDescription>Click a loan to pay or view amortization</CardDescription>
                </div>
                <Link href="/customer/loans" className="text-xs font-medium text-[#2563EB] hover:underline">
                  View all
                </Link>
              </CardHeader>
              <CardContent>
                {loans.length === 0 ? (
                  <EmptyState
                    title="No disbursed loans"
                    description="Once an application is approved and disbursed, your repayment schedule appears here."
                  />
                ) : (
                  <div className="space-y-2.5">
                    {loans.slice(0, 5).map((l) => (
                      <Link
                        key={l.id}
                        href={`/loans/${l.id}`}
                        className="flex items-center justify-between rounded-xl border border-border p-3 text-xs hover:bg-muted/40"
                      >
                        <div className="flex items-center gap-3">
                          <Wallet className="h-4 w-4 text-[#2563EB]" />
                          <div>
                            <p className="font-mono font-semibold">{l.loan_number}</p>
                            <p className="text-muted-foreground">
                              EMI {formatCurrency(l.monthly_emi)} • Next: {formatDate(l.next_due_date)}
                            </p>
                          </div>
                        </div>
                        <div className="flex items-center gap-2">
                          <StatusBadge status={l.status} />
                          <ArrowRight className="h-3.5 w-3.5 text-muted-foreground" />
                        </div>
                      </Link>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        </div>
      )}
    </AppShell>
  );
}
