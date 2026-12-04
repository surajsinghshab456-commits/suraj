"use client";

import React, { useEffect, useState } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  AlertTriangle,
  Banknote,
  CheckCircle2,
  Clock,
  FileSpreadsheet,
  TrendingUp,
  Wallet,
  XCircle,
} from "lucide-react";
import { api } from "@/services/api";
import { formatCurrency } from "@/lib/utils";
import type { DashboardCharts, DashboardSummary } from "@/types";
import {
  AlertBanner,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  Skeleton,
} from "@/components/ui/primitives";

const STATUS_COLORS: Record<string, string> = {
  Approved: "#16A34A",
  Pending: "#F59E0B",
  Rejected: "#DC2626",
};

const RISK_COLORS: Record<string, string> = {
  low: "#16A34A",
  medium: "#F59E0B",
  high: "#DC2626",
};

export function DashboardView({ scopeLabel = "Portfolio" }: { scopeLabel?: string }) {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [charts, setCharts] = useState<DashboardCharts | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      api.get<DashboardSummary>("/dashboard/summary"),
      api.get<DashboardCharts>("/dashboard/charts"),
    ])
      .then(([sum, ch]) => {
        setSummary(sum);
        setCharts(ch);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load dashboard"))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 8 }).map((_, i) => (
            <Skeleton key={i} className="h-28" />
          ))}
        </div>
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <Skeleton className="h-72" />
          <Skeleton className="h-72" />
        </div>
      </div>
    );
  }

  if (error || !summary || !charts) {
    return (
      <AlertBanner
        variant="danger"
        title="Dashboard Unavailable"
        description={error || "Unable to fetch analytics from the database."}
      />
    );
  }

  const kpis = [
    {
      label: "Total Loan Applications",
      value: summary.total_applications.toLocaleString(),
      sub: `${scopeLabel} submissions`,
      icon: FileSpreadsheet,
      tone: "text-[#2563EB] bg-blue-50 dark:bg-blue-950/40",
    },
    {
      label: "Approved Loans",
      value: summary.approved_loans.toLocaleString(),
      sub: "Approved, disbursed & closed",
      icon: CheckCircle2,
      tone: "text-[#16A34A] bg-emerald-50 dark:bg-emerald-950/40",
    },
    {
      label: "Pending Applications",
      value: summary.pending_applications.toLocaleString(),
      sub: "Awaiting review or docs",
      icon: Clock,
      tone: "text-[#F59E0B] bg-amber-50 dark:bg-amber-950/40",
    },
    {
      label: "Rejected Applications",
      value: summary.rejected_applications.toLocaleString(),
      sub: "Declined after review",
      icon: XCircle,
      tone: "text-[#DC2626] bg-red-50 dark:bg-red-950/40",
    },
    {
      label: "Total Loan Disbursed",
      value: formatCurrency(summary.total_loan_disbursed),
      sub: `${summary.active_loans_count} active loans`,
      icon: Banknote,
      tone: "text-[#2563EB] bg-blue-50 dark:bg-blue-950/40",
    },
    {
      label: "Total Outstanding Amount",
      value: formatCurrency(summary.total_outstanding_amount),
      sub: "Remaining principal balance",
      icon: Wallet,
      tone: "text-[#111827] bg-slate-100 dark:text-slate-200 dark:bg-slate-800",
    },
    {
      label: "Average Loan Amount",
      value: formatCurrency(summary.average_loan_amount),
      sub: "Mean principal size",
      icon: TrendingUp,
      tone: "text-[#16A34A] bg-emerald-50 dark:bg-emerald-950/40",
    },
    {
      label: "Portfolio at Risk",
      value: `${summary.portfolio_at_risk_percent}%`,
      sub: `${formatCurrency(summary.portfolio_at_risk_amount)} (${summary.overdue_loans_count} overdue)`,
      icon: AlertTriangle,
      tone:
        summary.portfolio_at_risk_percent > 10
          ? "text-[#DC2626] bg-red-50 dark:bg-red-950/40"
          : "text-[#F59E0B] bg-amber-50 dark:bg-amber-950/40",
    },
  ];

  return (
    <div className="space-y-6">
      {/* 8 KPI Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {kpis.map((kpi) => {
          const Icon = kpi.icon;
          return (
            <Card key={kpi.label} className="hover:shadow-md">
              <CardContent className="flex items-start justify-between p-5">
                <div>
                  <p className="text-xs font-medium text-muted-foreground">{kpi.label}</p>
                  <p className="mt-1.5 font-mono text-2xl font-bold tracking-tight">{kpi.value}</p>
                  <p className="mt-1 text-[11px] text-muted-foreground">{kpi.sub}</p>
                </div>
                <div className={`flex h-10 w-10 items-center justify-center rounded-xl ${kpi.tone}`}>
                  <Icon className="h-5 w-5" />
                </div>
              </CardContent>
            </Card>
          );
        })}
      </div>

      {/* AI Financial Insights */}
      {charts.insights.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>AI Financial Portfolio Insights</CardTitle>
            <CardDescription>
              Computed directly from current database balances, risk assessments, and repayment records
            </CardDescription>
          </CardHeader>
          <CardContent className="grid grid-cols-1 gap-3 md:grid-cols-2">
            {charts.insights.map((ins, i) => (
              <AlertBanner
                key={i}
                variant={
                  ins.severity === "danger"
                    ? "danger"
                    : ins.severity === "warning"
                    ? "warning"
                    : ins.severity === "success"
                    ? "success"
                    : "info"
                }
                title={ins.title}
                description={ins.detail}
              />
            ))}
          </CardContent>
        </Card>
      )}

      {/* Charts Row 1: A & B */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>A. Loan Application Trends</CardTitle>
            <CardDescription>Monthly submissions vs approved and rejected applications</CardDescription>
          </CardHeader>
          <CardContent className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts.application_trends}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="approved" name="Approved" fill="#16A34A" radius={[4, 4, 0, 0]} />
                <Bar dataKey="pending" name="Pending" fill="#F59E0B" radius={[4, 4, 0, 0]} />
                <Bar dataKey="rejected" name="Rejected" fill="#DC2626" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>B. Loan Distribution by Category</CardTitle>
            <CardDescription>Personal, Education, Home, Business, and Vehicle loan demand</CardDescription>
          </CardHeader>
          <CardContent className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts.loan_distribution} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                <XAxis type="number" tick={{ fontSize: 11 }} />
                <YAxis dataKey="loan_type" type="category" width={85} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="count" name="Applications" fill="#2563EB" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>

      {/* Charts Row 2: C & E */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>C. Loan Approval Analysis</CardTitle>
            <CardDescription>Approval, pending, and rejection share (%)</CardDescription>
          </CardHeader>
          <CardContent className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={charts.approval_analysis}
                  dataKey="count"
                  nameKey="status"
                  cx="50%"
                  cy="50%"
                  innerRadius={55}
                  outerRadius={90}
                  paddingAngle={3}
                  label={({ status, percentage }) => `${status} (${percentage}%)`}
                >
                  {charts.approval_analysis.map((entry) => (
                    <Cell key={entry.status} fill={STATUS_COLORS[entry.status] || "#2563EB"} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>E. AI Credit Risk Distribution</CardTitle>
            <CardDescription>Educational demonstration thresholds (&lt;20% Low, 20–50% Med, &gt;50% High)</CardDescription>
          </CardHeader>
          <CardContent className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts.risk_distribution}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                <XAxis dataKey="category" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" name="Applications" radius={[6, 6, 0, 0]}>
                  {charts.risk_distribution.map((entry) => (
                    <Cell key={entry.key} fill={RISK_COLORS[entry.key] || "#2563EB"} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>

      {/* Charts Row 3: D & F */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>D. Repayment Analytics</CardTitle>
            <CardDescription>Monthly scheduled obligations vs collected and overdue amounts</CardDescription>
          </CardHeader>
          <CardContent className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={charts.repayment_analytics}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} tickFormatter={(v) => `$${Math.round(v / 1000)}k`} />
                <Tooltip formatter={(v: number) => formatCurrency(v)} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Line type="monotone" dataKey="scheduled" name="Scheduled" stroke="#64748B" strokeWidth={2} />
                <Line type="monotone" dataKey="repaid" name="Repaid" stroke="#16A34A" strokeWidth={2.5} />
                <Line type="monotone" dataKey="overdue" name="Overdue" stroke="#DC2626" strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>F. Monthly Financial Performance</CardTitle>
            <CardDescription>Loan disbursement, principal recovered, and cumulative outstanding principal</CardDescription>
          </CardHeader>
          <CardContent className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={charts.financial_performance}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} tickFormatter={(v) => `$${Math.round(v / 1000)}k`} />
                <Tooltip formatter={(v: number) => formatCurrency(v)} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Area
                  type="monotone"
                  dataKey="outstanding_principal"
                  name="Outstanding Principal"
                  stroke="#111827"
                  fill="#111827"
                  fillOpacity={0.12}
                />
                <Area
                  type="monotone"
                  dataKey="disbursed"
                  name="Disbursed"
                  stroke="#2563EB"
                  fill="#2563EB"
                  fillOpacity={0.18}
                />
                <Area
                  type="monotone"
                  dataKey="principal_recovered"
                  name="Principal Recovered"
                  stroke="#16A34A"
                  fill="#16A34A"
                  fillOpacity={0.2}
                />
              </AreaChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
