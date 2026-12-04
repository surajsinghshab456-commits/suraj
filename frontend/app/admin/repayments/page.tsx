"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { CreditCard, ExternalLink } from "lucide-react";
import { toast } from "sonner";
import { AppShell } from "@/components/AppShell";
import { api } from "@/services/api";
import { formatCurrency, formatDate, formatLabel } from "@/lib/utils";
import type { Loan, Repayment } from "@/types";
import {
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  Input,
  Label,
  SelectInput,
  Skeleton,
  StatusBadge,
} from "@/components/ui/primitives";

export default function AdminRepaymentsPage() {
  const [loans, setLoans] = useState<Loan[]>([]);
  const [repayments, setRepayments] = useState<Repayment[]>([]);
  const [loading, setLoading] = useState(true);

  const [selectedLoanId, setSelectedLoanId] = useState<string>("");
  const [amountPaid, setAmountPaid] = useState<string>("");
  const [method, setMethod] = useState("simulated_ach");
  const [notes, setNotes] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [loanData, repData] = await Promise.all([
        api.get<Loan[]>("/loans"),
        api.get<Repayment[]>("/repayments"),
      ]);
      setLoans(loanData);
      setRepayments(repData);
      const firstActive = loanData.find((l) => l.status === "active");
      if (firstActive) {
        setSelectedLoanId((prev) => {
          if (!prev) {
            setAmountPaid(String(firstActive.monthly_emi));
            return String(firstActive.id);
          }
          return prev;
        });
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load().catch(() => {});
  }, [load]);

  const handleRecordRepayment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedLoanId || !amountPaid) return;
    setSubmitting(true);
    try {
      await api.post("/repayments", {
        loan_id: Number(selectedLoanId),
        amount_paid: Number(amountPaid),
        payment_method: method,
        notes,
      });
      toast.success("Simulated repayment recorded and schedule updated");
      setNotes("");
      await load();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to record repayment");
    } finally {
      setSubmitting(false);
    }
  };

  const activeLoans = loans.filter((l) => l.status === "active");

  return (
    <AppShell
      allowedRoles={["admin"]}
      title="Loan Repayment Management"
      subtitle="Track active loans, overdue installments, and record simulated EMI payments"
    >
      <div className="space-y-6">
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          {/* Record Simulated Repayment */}
          <Card className="lg:col-span-4">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <CreditCard className="h-4 w-4 text-[#2563EB]" /> Record Simulated Payment
              </CardTitle>
              <CardDescription>Educational ledger only — no real payment gateway.</CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleRecordRepayment} className="space-y-3.5">
                <div className="space-y-1">
                  <Label>Select Active Loan</Label>
                  <SelectInput
                    value={selectedLoanId}
                    onChange={(e) => {
                      setSelectedLoanId(e.target.value);
                      const found = activeLoans.find((l) => String(l.id) === e.target.value);
                      if (found) setAmountPaid(String(found.monthly_emi));
                    }}
                  >
                    {activeLoans.map((l) => (
                      <option key={l.id} value={l.id}>
                        {l.loan_number} — {l.customer_name} (Bal: {formatCurrency(l.outstanding_principal)})
                      </option>
                    ))}
                  </SelectInput>
                </div>

                <div className="space-y-1">
                  <Label>Payment Amount ($)</Label>
                  <Input
                    type="number"
                    step="0.01"
                    min="1"
                    required
                    value={amountPaid}
                    onChange={(e) => setAmountPaid(e.target.value)}
                  />
                </div>

                <div className="space-y-1">
                  <Label>Simulated Method</Label>
                  <SelectInput value={method} onChange={(e) => setMethod(e.target.value)}>
                    <option value="simulated_ach">Simulated ACH Transfer</option>
                    <option value="simulated_wire">Simulated Wire</option>
                    <option value="simulated_card">Simulated Card</option>
                  </SelectInput>
                </div>

                <div className="space-y-1">
                  <Label>Reference Note</Label>
                  <Input
                    placeholder="Optional receipt note..."
                    value={notes}
                    onChange={(e) => setNotes(e.target.value)}
                  />
                </div>

                <Button type="submit" variant="secondary" className="w-full" disabled={submitting || activeLoans.length === 0}>
                  {submitting ? "Recording..." : "Record Simulated Repayment"}
                </Button>
              </form>
            </CardContent>
          </Card>

          {/* Active & Closed Loans Table */}
          <Card className="lg:col-span-8">
            <CardHeader>
              <CardTitle>Loan Portfolio Ledger ({loans.length})</CardTitle>
              <CardDescription>Click any loan to inspect its full amortization schedule</CardDescription>
            </CardHeader>
            <CardContent>
              {loading ? (
                <Skeleton className="h-64 w-full" />
              ) : (
                <div className="max-h-96 overflow-auto rounded-xl border border-border">
                  <table className="w-full text-left text-xs">
                    <thead className="sticky top-0 bg-muted/95 text-muted-foreground">
                      <tr>
                        <th className="px-3 py-2.5 font-semibold">Loan #</th>
                        <th className="px-3 py-2.5 font-semibold">Borrower</th>
                        <th className="px-3 py-2.5 font-semibold">EMI</th>
                        <th className="px-3 py-2.5 font-semibold">Outstanding</th>
                        <th className="px-3 py-2.5 font-semibold">Next Due</th>
                        <th className="px-3 py-2.5 font-semibold">Status</th>
                        <th className="px-3 py-2.5 text-right font-semibold">Schedule</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-border">
                      {loans.map((l) => (
                        <tr key={l.id} className="hover:bg-muted/40">
                          <td className="px-3 py-2.5 font-mono font-semibold text-[#2563EB]">
                            {l.loan_number}
                          </td>
                          <td className="px-3 py-2.5 font-medium">{l.customer_name}</td>
                          <td className="px-3 py-2.5 font-mono">{formatCurrency(l.monthly_emi)}</td>
                          <td className="px-3 py-2.5 font-mono">
                            {formatCurrency(l.outstanding_principal)}
                            {l.overdue_count > 0 && (
                              <span className="ml-1 text-[10px] font-bold text-[#DC2626]">
                                ({l.overdue_count} overdue)
                              </span>
                            )}
                          </td>
                          <td className="px-3 py-2.5">{formatDate(l.next_due_date)}</td>
                          <td className="px-3 py-2.5">
                            <StatusBadge status={l.status} />
                          </td>
                          <td className="px-3 py-2.5 text-right">
                            <Link href={`/loans/${l.id}`}>
                              <Button variant="outline" size="sm">
                                View <ExternalLink className="h-3 w-3" />
                              </Button>
                            </Link>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Recent Repayments */}
        <Card>
          <CardHeader>
            <CardTitle>Recent Simulated Repayments ({repayments.length})</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="max-h-80 overflow-auto rounded-xl border border-border">
              <table className="w-full text-left text-xs">
                <thead className="sticky top-0 bg-muted/95 text-muted-foreground">
                  <tr>
                    <th className="px-4 py-2.5 font-semibold">Receipt #</th>
                    <th className="px-4 py-2.5 font-semibold">Loan #</th>
                    <th className="px-4 py-2.5 font-semibold">Customer</th>
                    <th className="px-4 py-2.5 font-semibold">Paid</th>
                    <th className="px-4 py-2.5 font-semibold">Principal</th>
                    <th className="px-4 py-2.5 font-semibold">Interest</th>
                    <th className="px-4 py-2.5 font-semibold">Method</th>
                    <th className="px-4 py-2.5 font-semibold">Date</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border font-mono">
                  {repayments.slice(0, 30).map((r) => (
                    <tr key={r.id} className="hover:bg-muted/40">
                      <td className="px-4 py-2 font-semibold">{r.receipt_number}</td>
                      <td className="px-4 py-2 text-[#2563EB]">{r.loan_number}</td>
                      <td className="px-4 py-2 font-sans">{r.customer_name}</td>
                      <td className="px-4 py-2 font-semibold">{formatCurrency(r.amount_paid)}</td>
                      <td className="px-4 py-2 text-emerald-600">{formatCurrency(r.principal_paid)}</td>
                      <td className="px-4 py-2 text-amber-600">{formatCurrency(r.interest_paid)}</td>
                      <td className="px-4 py-2 font-sans">{formatLabel(r.payment_method)}</td>
                      <td className="px-4 py-2 font-sans text-muted-foreground">{formatDate(r.payment_date)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      </div>
    </AppShell>
  );
}
