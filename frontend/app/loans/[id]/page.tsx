"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { ArrowLeft, CreditCard, Wallet } from "lucide-react";
import { toast } from "sonner";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/hooks/useAuth";
import { api } from "@/services/api";
import { formatCurrency, formatDate, formatLabel } from "@/lib/utils";
import type { Loan, Repayment, RepaymentScheduleItem } from "@/types";
import {
  AlertBanner,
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

export default function LoanDetailsPage() {
  const params = useParams();
  const router = useRouter();
  const { user } = useAuth();
  const loanId = Number(params?.id);

  const [loan, setLoan] = useState<Loan | null>(null);
  const [schedule, setSchedule] = useState<RepaymentScheduleItem[]>([]);
  const [repayments, setRepayments] = useState<Repayment[]>([]);
  const [loading, setLoading] = useState(true);

  const [payAmount, setPayAmount] = useState("");
  const [payMethod, setPayMethod] = useState("simulated_ach");
  const [payNote, setPayNote] = useState("");
  const [paying, setPaying] = useState(false);

  const loadAll = useCallback(async () => {
    if (!loanId) return;
    setLoading(true);
    try {
      const [loanData, schedData, repData] = await Promise.all([
        api.get<Loan>(`/loans/${loanId}`),
        api.get<RepaymentScheduleItem[]>(`/emi/${loanId}/schedule`),
        api.get<Repayment[]>(`/repayments?loan_id=${loanId}`),
      ]);
      setLoan(loanData);
      setSchedule(schedData);
      setRepayments(repData);
      setPayAmount(String(loanData.monthly_emi));
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to load loan details");
    } finally {
      setLoading(false);
    }
  }, [loanId]);

  useEffect(() => {
    if (user) loadAll();
  }, [user, loadAll]);

  const handleSimulatePayment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!loan || !payAmount) return;
    setPaying(true);
    try {
      await api.post("/repayments", {
        loan_id: loan.id,
        amount_paid: Number(payAmount),
        payment_method: payMethod,
        notes: payNote,
      });
      toast.success("Simulated repayment recorded!");
      setPayNote("");
      await loadAll();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Payment failed");
    } finally {
      setPaying(false);
    }
  };

  return (
    <AppShell
      title={loan ? `Loan ${loan.loan_number}` : "Loan Details"}
      subtitle="Outstanding balance, installment schedule, and simulated repayment ledger"
    >
      <div className="space-y-6">
        <Button variant="outline" size="sm" onClick={() => router.back()}>
          <ArrowLeft className="h-3.5 w-3.5" /> Back
        </Button>

        {loading ? (
          <Skeleton className="h-72 w-full" />
        ) : !loan ? (
          <AlertBanner
            variant="danger"
            title="Loan Not Found"
            description="Unable to locate this loan record."
          />
        ) : (
          <>
            {/* Overview */}
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <Card>
                <CardContent className="p-5">
                  <p className="text-xs text-muted-foreground">Principal Disbursed</p>
                  <p className="mt-1 font-mono text-2xl font-bold">{formatCurrency(loan.principal_amount)}</p>
                  <p className="mt-1 text-[11px] text-muted-foreground">
                    {loan.loan_product_name} ({loan.interest_rate}%)
                  </p>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-5">
                  <p className="text-xs text-muted-foreground">Outstanding Principal</p>
                  <p className="mt-1 font-mono text-2xl font-bold text-[#2563EB]">
                    {formatCurrency(loan.outstanding_principal)}
                  </p>
                  <p className="mt-1 text-[11px] text-muted-foreground">
                    Remaining interest: {formatCurrency(loan.outstanding_interest)}
                  </p>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-5">
                  <p className="text-xs text-muted-foreground">Monthly EMI</p>
                  <p className="mt-1 font-mono text-2xl font-bold">{formatCurrency(loan.monthly_emi)}</p>
                  <p className="mt-1 text-[11px] text-muted-foreground">
                    Next Due: {formatDate(loan.next_due_date)}
                  </p>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-5">
                  <p className="text-xs text-muted-foreground">Loan Status</p>
                  <div className="mt-2">
                    <StatusBadge status={loan.status} />
                  </div>
                  <p className="mt-2 text-[11px] text-muted-foreground">
                    {loan.overdue_count} overdue installment(s)
                  </p>
                </CardContent>
              </Card>
            </div>

            <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
              {/* Simulated Payment Form */}
              <Card className="lg:col-span-4">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <CreditCard className="h-4 w-4 text-[#2563EB]" /> Make Simulated Payment
                  </CardTitle>
                  <CardDescription>Educational payment simulation (no real gateway)</CardDescription>
                </CardHeader>
                <CardContent>
                  {loan.status === "closed" ? (
                    <AlertBanner
                      variant="success"
                      title="Loan Fully Repaid"
                      description="All principal and interest balances have been settled."
                    />
                  ) : (
                    <form onSubmit={handleSimulatePayment} className="space-y-3">
                      <div className="space-y-1">
                        <Label>Amount ($)</Label>
                        <Input
                          type="number"
                          step="0.01"
                          min="1"
                          required
                          value={payAmount}
                          onChange={(e) => setPayAmount(e.target.value)}
                        />
                      </div>
                      <div className="space-y-1">
                        <Label>Simulated Method</Label>
                        <SelectInput value={payMethod} onChange={(e) => setPayMethod(e.target.value)}>
                          <option value="simulated_ach">Simulated ACH</option>
                          <option value="simulated_wire">Simulated Wire</option>
                          <option value="simulated_card">Simulated Card</option>
                        </SelectInput>
                      </div>
                      <div className="space-y-1">
                        <Label>Note</Label>
                        <Input value={payNote} onChange={(e) => setPayNote(e.target.value)} />
                      </div>
                      <Button type="submit" variant="secondary" className="w-full" disabled={paying}>
                        {paying ? "Processing..." : "Record Simulated Repayment"}
                      </Button>
                    </form>
                  )}
                </CardContent>
              </Card>

              {/* Schedule */}
              <Card className="lg:col-span-8">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Wallet className="h-4 w-4 text-[#2563EB]" /> Installment Schedule ({schedule.length})
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="max-h-96 overflow-auto rounded-xl border border-border">
                    <table className="w-full text-left text-xs">
                      <thead className="sticky top-0 bg-muted/95 text-muted-foreground">
                        <tr>
                          <th className="px-3 py-2 font-semibold">#</th>
                          <th className="px-3 py-2 font-semibold">Due Date</th>
                          <th className="px-3 py-2 font-semibold">EMI</th>
                          <th className="px-3 py-2 font-semibold">Principal</th>
                          <th className="px-3 py-2 font-semibold">Interest</th>
                          <th className="px-3 py-2 font-semibold">Paid</th>
                          <th className="px-3 py-2 font-semibold">Status</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-border font-mono">
                        {schedule.map((s) => (
                          <tr key={s.id} className="hover:bg-muted/40">
                            <td className="px-3 py-2">{s.installment_number}</td>
                            <td className="px-3 py-2 font-sans">{formatDate(s.due_date)}</td>
                            <td className="px-3 py-2">{formatCurrency(s.emi_amount)}</td>
                            <td className="px-3 py-2 text-emerald-600">{formatCurrency(s.principal_component)}</td>
                            <td className="px-3 py-2 text-amber-600">{formatCurrency(s.interest_component)}</td>
                            <td className="px-3 py-2">{formatCurrency(s.paid_amount)}</td>
                            <td className="px-3 py-2 font-sans">
                              <StatusBadge status={s.status} />
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </CardContent>
              </Card>
            </div>

            {/* Repayment Receipts */}
            <Card>
              <CardHeader>
                <CardTitle>Repayment Receipts ({repayments.length})</CardTitle>
              </CardHeader>
              <CardContent>
                {repayments.length === 0 ? (
                  <p className="text-xs text-muted-foreground">No repayments recorded yet.</p>
                ) : (
                  <div className="overflow-x-auto rounded-xl border border-border">
                    <table className="w-full text-left text-xs">
                      <thead className="bg-muted/80 text-muted-foreground">
                        <tr>
                          <th className="px-4 py-2 font-semibold">Receipt #</th>
                          <th className="px-4 py-2 font-semibold">Amount Paid</th>
                          <th className="px-4 py-2 font-semibold">Principal</th>
                          <th className="px-4 py-2 font-semibold">Interest</th>
                          <th className="px-4 py-2 font-semibold">Method</th>
                          <th className="px-4 py-2 font-semibold">Date</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-border font-mono">
                        {repayments.map((r) => (
                          <tr key={r.id}>
                            <td className="px-4 py-2 font-semibold">{r.receipt_number}</td>
                            <td className="px-4 py-2">{formatCurrency(r.amount_paid)}</td>
                            <td className="px-4 py-2 text-emerald-600">{formatCurrency(r.principal_paid)}</td>
                            <td className="px-4 py-2 text-amber-600">{formatCurrency(r.interest_paid)}</td>
                            <td className="px-4 py-2 font-sans">{formatLabel(r.payment_method)}</td>
                            <td className="px-4 py-2 font-sans text-muted-foreground">{formatDate(r.payment_date)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </CardContent>
            </Card>
          </>
        )}
      </div>
    </AppShell>
  );
}
