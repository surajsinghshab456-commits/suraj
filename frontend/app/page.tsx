"use client";

import React from "react";
import Link from "next/link";
import {
  Activity,
  ArrowRight,
  BarChart3,
  Calculator,
  CheckCircle2,
  FileBarChart2,
  ShieldAlert,
  ShieldCheck,
  Wallet,
} from "lucide-react";
import { useAuth, getHomePathForRole } from "@/hooks/useAuth";
import { Button, Card, CardContent } from "@/components/ui/primitives";

export default function LandingPage() {
  const { user } = useAuth();

  return (
    <div className="min-h-screen bg-[#F8FAFC] text-[#111827] dark:bg-background dark:text-foreground">
      {/* Header */}
      <header className="sticky top-0 z-30 border-b border-border bg-card/90 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#2563EB] text-white shadow">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <div>
              <span className="text-base font-bold tracking-tight">LoanWise AI</span>
              <span className="ml-2 hidden rounded-full bg-blue-100 px-2 py-0.5 text-[10px] font-semibold text-[#2563EB] sm:inline-block">
                FinTech Credit Platform
              </span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <Link href="/emi-calculator">
              <Button variant="ghost" size="sm">EMI Calculator</Button>
            </Link>
            {user ? (
              <Link href={getHomePathForRole(user.role)}>
                <Button variant="secondary" size="sm">
                  Open Dashboard <ArrowRight className="h-3.5 w-3.5" />
                </Button>
              </Link>
            ) : (
              <>
                <Link href="/login">
                  <Button variant="outline" size="sm">Sign In</Button>
                </Link>
                <Link href="/register">
                  <Button variant="secondary" size="sm">Get Started</Button>
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="relative overflow-hidden bg-[#111827] py-20 text-white">
        <div className="mx-auto max-w-7xl px-4 sm:px-6">
          <div className="grid grid-cols-1 items-center gap-12 lg:grid-cols-12">
            <div className="space-y-6 lg:col-span-7">
              <span className="inline-flex items-center gap-2 rounded-full border border-blue-500/30 bg-blue-500/10 px-3 py-1 text-xs font-medium text-blue-300">
                <Activity className="h-3.5 w-3.5" /> Explainable ML Risk Scoring & Loan Lifecycle Engine
              </span>
              <h1 className="text-4xl font-bold tracking-tight sm:text-5xl">
                Intelligent Loan Management &amp; Credit Risk Analytics
              </h1>
              <p className="max-w-2xl text-base leading-relaxed text-slate-300">
                LoanWise AI unifies loan origination, Scikit-learn default probability estimation,
                amortization scheduling, simulated repayment tracking, and executive PDF/Excel reporting
                in one role-based FinTech SaaS platform.
              </p>
              <div className="flex flex-wrap gap-3">
                <Link href="/login">
                  <Button variant="secondary" size="lg">
                    Launch Demo Workspace <ArrowRight className="h-4 w-4" />
                  </Button>
                </Link>
                <Link href="/emi-calculator">
                  <Button
                    variant="outline"
                    size="lg"
                    className="border-slate-700 bg-slate-800/60 text-white hover:bg-slate-800"
                  >
                    <Calculator className="h-4 w-4" /> Try EMI Calculator
                  </Button>
                </Link>
              </div>
              <p className="text-xs text-slate-400">
                Educational FinTech Simulation: Uses synthetic borrower datasets only. Does not connect
                to real banking systems or issue legally binding lending decisions.
              </p>
            </div>

            {/* Hero Feature Snapshot Card */}
            <div className="lg:col-span-5">
              <div className="rounded-2xl border border-slate-800 bg-slate-900/90 p-6 shadow-2xl">
                <div className="flex items-center justify-between border-b border-slate-800 pb-4">
                  <div>
                    <p className="text-xs text-slate-400">AI Underwriting Decision-Support</p>
                    <p className="text-lg font-semibold">Three Role Workspaces</p>
                  </div>
                  <span className="rounded-lg bg-emerald-500/15 px-2.5 py-1 text-xs font-semibold text-emerald-400">
                    RBAC Enforced
                  </span>
                </div>
                <div className="mt-4 space-y-3 text-sm">
                  <div className="flex items-start gap-3 rounded-xl bg-slate-800/60 p-3">
                    <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-blue-400" />
                    <div>
                      <p className="font-semibold">Administrator</p>
                      <p className="text-xs text-slate-400">
                        Portfolio KPIs, 6 live analytics charts, loan products, approvals, disbursements, and PDF/CSV/Excel exports.
                      </p>
                    </div>
                  </div>
                  <div className="flex items-start gap-3 rounded-xl bg-slate-800/60 p-3">
                    <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
                    <div>
                      <p className="font-semibold">Loan Officer</p>
                      <p className="text-xs text-slate-400">
                        Assigned application queue, explainable ML risk breakdown, affordability checks, and review recommendations.
                      </p>
                    </div>
                  </div>
                  <div className="flex items-start gap-3 rounded-xl bg-slate-800/60 p-3">
                    <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
                    <div>
                      <p className="font-semibold">Customer</p>
                      <p className="text-xs text-slate-400">
                        Submit loan applications, check eligibility, inspect amortization schedules, and record simulated repayments.
                      </p>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Capabilities */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
        <div className="mb-10 text-center">
          <h2 className="text-2xl font-bold tracking-tight sm:text-3xl">
            Enterprise FinTech Architecture
          </h2>
          <p className="mt-2 text-sm text-muted-foreground">
            Built with Next.js App Router, FastAPI, SQLAlchemy, Scikit-learn, and ReportLab.
          </p>
        </div>

        <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
          {[
            {
              icon: ShieldAlert,
              title: "Explainable Credit Risk ML",
              desc: "Trained on 3,000 synthetic records comparing Logistic Regression, Random Forest, and Gradient Boosting with ROC-AUC evaluation and contributing factor explanations.",
            },
            {
              icon: BarChart3,
              title: "Real-Time Portfolio Analytics",
              desc: "Database-driven KPIs including Portfolio at Risk (PAR), approval funnel, disbursement vs recovery curves, and loan category distribution.",
            },
            {
              icon: Wallet,
              title: "Amortization & Repayments",
              desc: "Decimal-accurate EMI engine with zero-interest support, installment status tracking (Upcoming, Paid, Overdue, Partially Paid), and receipts.",
            },
            {
              icon: Activity,
              title: "Loan Eligibility Analyzer",
              desc: "Computes Debt-to-Income, Loan-to-Income, post-EMI monthly surplus, financial warnings, and manual verification checklists.",
            },
            {
              icon: FileBarChart2,
              title: "Automated PDF, CSV & Excel Reports",
              desc: "Generates branded financial reports with summary tables, embedded charts, and database-backed observations.",
            },
            {
              icon: ShieldCheck,
              title: "Security & Audit Logging",
              desc: "JWT authentication, bcrypt hashing, backend RBAC isolation, auth rate limiting, and immutable administrative audit trails.",
            },
          ].map((feat) => {
            const Icon = feat.icon;
            return (
              <Card key={feat.title} className="hover:shadow-md">
                <CardContent className="p-6">
                  <div className="mb-4 flex h-10 w-10 items-center justify-center rounded-xl bg-blue-50 text-[#2563EB] dark:bg-blue-950/40">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="text-base font-semibold">{feat.title}</h3>
                  <p className="mt-2 text-xs leading-relaxed text-muted-foreground">{feat.desc}</p>
                </CardContent>
              </Card>
            );
          })}
        </div>
      </section>
    </div>
  );
}
