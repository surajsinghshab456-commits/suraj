"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ExternalLink, Wallet } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { api } from "@/services/api";
import { formatCurrency, formatDate } from "@/lib/utils";
import type { Loan } from "@/types";
import {
  Button,
  Card,
  CardContent,
  EmptyState,
  Skeleton,
  StatusBadge,
} from "@/components/ui/primitives";

export default function CustomerLoansPage() {
  const [loans, setLoans] = useState<Loan[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get<Loan[]>("/loans")
      .then(setLoans)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  return (
    <AppShell
      allowedRoles={["customer"]}
      title="My Loans & Schedules"
      subtitle="Inspect outstanding principal, monthly EMI schedules, and record simulated payments"
    >
      {loading ? (
        <Skeleton className="h-64 w-full" />
      ) : loans.length === 0 ? (
        <EmptyState
          title="No active or closed loans yet"
          description="Apply for a synthetic loan and have an administrator disburse it to view your amortization schedule."
          action={
            <Link href="/customer/apply">
              <Button variant="secondary">Apply for a Loan</Button>
            </Link>
          }
        />
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {loans.map((l) => (
            <Card key={l.id}>
              <CardContent className="space-y-4 p-5">
                <div className="flex items-start justify-between">
                  <div className="flex items-center gap-2.5">
                    <Wallet className="h-5 w-5 text-[#2563EB]" />
                    <div>
                      <p className="font-mono font-bold">{l.loan_number}</p>
                      <p className="text-xs text-muted-foreground">{l.loan_product_name}</p>
                    </div>
                  </div>
                  <StatusBadge status={l.status} />
                </div>
                <div className="grid grid-cols-3 gap-2 rounded-xl bg-muted/50 p-3 text-xs">
                  <div>
                    <p className="text-muted-foreground">Principal</p>
                    <p className="font-mono font-semibold">{formatCurrency(l.principal_amount)}</p>
                  </div>
                  <div>
                    <p className="text-muted-foreground">Outstanding</p>
                    <p className="font-mono font-semibold text-[#2563EB]">
                      {formatCurrency(l.outstanding_principal)}
                    </p>
                  </div>
                  <div>
                    <p className="text-muted-foreground">Monthly EMI</p>
                    <p className="font-mono font-semibold">{formatCurrency(l.monthly_emi)}</p>
                  </div>
                </div>
                <div className="flex items-center justify-between text-xs">
                  <span className="text-muted-foreground">
                    Next Due: {formatDate(l.next_due_date)}
                  </span>
                  <Link href={`/loans/${l.id}`}>
                    <Button size="sm" variant="secondary">
                      Open Schedule &amp; Pay <ExternalLink className="h-3 w-3" />
                    </Button>
                  </Link>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </AppShell>
  );
}
