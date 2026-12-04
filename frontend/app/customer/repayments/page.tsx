"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { AppShell } from "@/components/AppShell";
import { api } from "@/services/api";
import { formatCurrency, formatDate, formatLabel } from "@/lib/utils";
import type { Repayment } from "@/types";
import { Card, CardContent, CardHeader, CardTitle, EmptyState, Skeleton } from "@/components/ui/primitives";

export default function CustomerRepaymentsPage() {
  const [repayments, setRepayments] = useState<Repayment[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get<Repayment[]>("/repayments")
      .then(setRepayments)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  return (
    <AppShell
      allowedRoles={["customer"]}
      title="Repayment History"
      subtitle="Complete ledger of your simulated EMI payments and principal/interest splits"
    >
      <Card>
        <CardHeader>
          <CardTitle>Simulated Payment Receipts ({repayments.length})</CardTitle>
        </CardHeader>
        <CardContent>
          {loading ? (
            <Skeleton className="h-64 w-full" />
          ) : repayments.length === 0 ? (
            <EmptyState
              title="No repayments recorded yet"
              description="Open an active loan from My Loans to record a simulated EMI payment."
            />
          ) : (
            <div className="overflow-x-auto rounded-xl border border-border">
              <table className="w-full text-left text-xs">
                <thead className="bg-muted/80 text-muted-foreground">
                  <tr>
                    <th className="px-4 py-2.5 font-semibold">Receipt #</th>
                    <th className="px-4 py-2.5 font-semibold">Loan #</th>
                    <th className="px-4 py-2.5 font-semibold">Amount Paid</th>
                    <th className="px-4 py-2.5 font-semibold">Principal</th>
                    <th className="px-4 py-2.5 font-semibold">Interest</th>
                    <th className="px-4 py-2.5 font-semibold">Method</th>
                    <th className="px-4 py-2.5 font-semibold">Date</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border font-mono">
                  {repayments.map((r) => (
                    <tr key={r.id} className="hover:bg-muted/40">
                      <td className="px-4 py-2.5 font-semibold">{r.receipt_number}</td>
                      <td className="px-4 py-2.5 text-[#2563EB]">
                        <Link href={`/loans/${r.loan_id}`} className="hover:underline">
                          {r.loan_number}
                        </Link>
                      </td>
                      <td className="px-4 py-2.5 font-semibold">{formatCurrency(r.amount_paid)}</td>
                      <td className="px-4 py-2.5 text-emerald-600">{formatCurrency(r.principal_paid)}</td>
                      <td className="px-4 py-2.5 text-amber-600">{formatCurrency(r.interest_paid)}</td>
                      <td className="px-4 py-2.5 font-sans">{formatLabel(r.payment_method)}</td>
                      <td className="px-4 py-2.5 font-sans text-muted-foreground">{formatDate(r.payment_date)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
    </AppShell>
  );
}
