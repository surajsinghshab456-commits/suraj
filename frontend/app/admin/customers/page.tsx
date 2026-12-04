"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Search, UserCheck } from "lucide-react";
import { toast } from "sonner";
import { AppShell } from "@/components/AppShell";
import { api } from "@/services/api";
import { formatCurrency, formatLabel } from "@/lib/utils";
import type { CustomerSummary } from "@/types";
import {
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  EmptyState,
  Input,
  SelectInput,
  Skeleton,
  StatusBadge,
} from "@/components/ui/primitives";

export default function AdminCustomersPage() {
  const [customers, setCustomers] = useState<CustomerSummary[]>([]);
  const [selected, setSelected] = useState<{
    summary: CustomerSummary;
    applications: Array<{
      id: number;
      application_number: string;
      loan_type: string;
      requested_amount: number;
      status: string;
    }>;
    loans: Array<{
      id: number;
      loan_number: string;
      principal_amount: number;
      outstanding_principal: number;
      status: string;
    }>;
  } | null>(null);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [employmentType, setEmploymentType] = useState("");
  const [minScore, setMinScore] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (search.trim()) params.set("search", search.trim());
      if (employmentType) params.set("employment_type", employmentType);
      if (minScore) params.set("min_credit_score", minScore);
      const data = await api.get<CustomerSummary[]>(`/customers?${params.toString()}`);
      setCustomers(data);
    } catch {
      setCustomers([]);
    } finally {
      setLoading(false);
    }
  }, [search, employmentType, minScore]);

  useEffect(() => {
    load();
  }, [load]);

  const inspectCustomer = async (id: number) => {
    try {
      const detail = await api.get<typeof selected>(`/customers/${id}`);
      setSelected(detail);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to load customer details");
    }
  };

  return (
    <AppShell
      allowedRoles={["admin", "loan_officer"]}
      title="Customer Management"
      subtitle="Borrower profiles, financial health, application history, and repayment performance"
    >
      <div className="space-y-6">
        <Card>
          <CardContent className="grid grid-cols-1 gap-3 p-4 md:grid-cols-4">
            <div className="relative md:col-span-2">
              <Search className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
              <Input
                className="pl-9"
                placeholder="Search customer by name or email..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
            </div>
            <SelectInput value={employmentType} onChange={(e) => setEmploymentType(e.target.value)}>
              <option value="">All Employment Types</option>
              <option value="salaried">Salaried</option>
              <option value="self_employed">Self-Employed</option>
              <option value="business_owner">Business Owner</option>
              <option value="freelancer">Freelancer</option>
              <option value="student">Student</option>
            </SelectInput>
            <SelectInput value={minScore} onChange={(e) => setMinScore(e.target.value)}>
              <option value="">Any Credit Score</option>
              <option value="750">750+ (Prime)</option>
              <option value="700">700+</option>
              <option value="650">650+</option>
            </SelectInput>
          </CardContent>
        </Card>

        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <div className="lg:col-span-7">
            <Card>
              <CardHeader>
                <CardTitle>Synthetic Customer Directory ({customers.length})</CardTitle>
              </CardHeader>
              <CardContent>
                {loading ? (
                  <Skeleton className="h-64 w-full" />
                ) : customers.length === 0 ? (
                  <EmptyState
                    title="No customers found"
                    description="Try clearing search or credit score filters."
                  />
                ) : (
                  <div className="overflow-x-auto rounded-xl border border-border">
                    <table className="w-full text-left text-xs">
                      <thead className="bg-muted/80 text-muted-foreground">
                        <tr>
                          <th className="px-4 py-3 font-semibold">Customer</th>
                          <th className="px-4 py-3 font-semibold">Income / Score</th>
                          <th className="px-4 py-3 font-semibold">Apps / Loans</th>
                          <th className="px-4 py-3 font-semibold">Outstanding</th>
                          <th className="px-4 py-3 text-right font-semibold">Inspect</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-border">
                        {customers.map((c) => (
                          <tr key={c.user.id} className="hover:bg-muted/40">
                            <td className="px-4 py-3">
                              <p className="font-semibold">{c.user.full_name}</p>
                              <p className="text-[11px] text-muted-foreground">{c.user.email}</p>
                            </td>
                            <td className="px-4 py-3 font-mono">
                              <p>{formatCurrency(c.user.customer_profile?.monthly_income)}</p>
                              <p className="text-[11px] text-muted-foreground">
                                Score: {c.user.customer_profile?.credit_score ?? "—"}
                              </p>
                            </td>
                            <td className="px-4 py-3">
                              {c.total_applications} apps / {c.active_loans_count} active
                            </td>
                            <td className="px-4 py-3 font-mono">
                              {formatCurrency(c.total_outstanding)}
                              {c.overdue_installments > 0 && (
                                <span className="ml-1.5 text-[10px] font-semibold text-[#DC2626]">
                                  ({c.overdue_installments} overdue)
                                </span>
                              )}
                            </td>
                            <td className="px-4 py-3 text-right">
                              <Button
                                size="sm"
                                variant="outline"
                                onClick={() => inspectCustomer(c.user.id)}
                              >
                                Profile
                              </Button>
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

          <div className="lg:col-span-5">
            {!selected ? (
              <Card className="flex min-h-[300px] items-center justify-center p-6 text-center">
                <div className="space-y-2">
                  <UserCheck className="mx-auto h-8 w-8 text-[#2563EB]" />
                  <p className="text-sm font-semibold">Select a customer</p>
                  <p className="text-xs text-muted-foreground">
                    Click &ldquo;Profile&rdquo; on any row to inspect borrower financials, applications, and active loans.
                  </p>
                </div>
              </Card>
            ) : (
              <Card>
                <CardHeader>
                  <CardTitle>{selected.summary.user.full_name}</CardTitle>
                  <CardDescription>{selected.summary.user.email}</CardDescription>
                </CardHeader>
                <CardContent className="space-y-4 text-xs">
                  <div className="grid grid-cols-2 gap-2.5 rounded-xl bg-muted/50 p-3">
                    <div>
                      <p className="text-muted-foreground">Employment</p>
                      <p className="font-semibold">
                        {formatLabel(selected.summary.user.customer_profile?.employment_type)}
                      </p>
                    </div>
                    <div>
                      <p className="text-muted-foreground">Credit Score</p>
                      <p className="font-mono font-semibold">
                        {selected.summary.user.customer_profile?.credit_score}
                      </p>
                    </div>
                    <div>
                      <p className="text-muted-foreground">Total Borrowed</p>
                      <p className="font-mono font-semibold">
                        {formatCurrency(selected.summary.total_borrowed)}
                      </p>
                    </div>
                    <div>
                      <p className="text-muted-foreground">Total Outstanding</p>
                      <p className="font-mono font-semibold">
                        {formatCurrency(selected.summary.total_outstanding)}
                      </p>
                    </div>
                  </div>

                  <div>
                    <p className="mb-2 font-semibold">Applications ({selected.applications.length})</p>
                    <div className="max-h-48 space-y-1.5 overflow-y-auto">
                      {selected.applications.map((a) => (
                        <Link
                          key={a.id}
                          href={`/applications/${a.id}`}
                          className="flex items-center justify-between rounded-xl border border-border p-2.5 hover:bg-muted/40"
                        >
                          <div>
                            <p className="font-mono font-semibold text-[#2563EB]">{a.application_number}</p>
                            <p className="text-[11px] text-muted-foreground">
                              {formatLabel(a.loan_type)} • {formatCurrency(a.requested_amount)}
                            </p>
                          </div>
                          <StatusBadge status={a.status} />
                        </Link>
                      ))}
                    </div>
                  </div>

                  <div>
                    <p className="mb-2 font-semibold">Loans ({selected.loans.length})</p>
                    <div className="max-h-40 space-y-1.5 overflow-y-auto">
                      {selected.loans.map((l) => (
                        <Link
                          key={l.id}
                          href={`/loans/${l.id}`}
                          className="flex items-center justify-between rounded-xl border border-border p-2.5 hover:bg-muted/40"
                        >
                          <div>
                            <p className="font-mono font-semibold">{l.loan_number}</p>
                            <p className="text-[11px] text-muted-foreground">
                              Outstanding {formatCurrency(l.outstanding_principal)}
                            </p>
                          </div>
                          <StatusBadge status={l.status} />
                        </Link>
                      ))}
                    </div>
                  </div>
                </CardContent>
              </Card>
            )}
          </div>
        </div>
      </div>
    </AppShell>
  );
}
