"use client";

import React, { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Activity, AlertTriangle, CheckCircle2, ShieldAlert } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/services/api";
import { formatCurrency } from "@/lib/utils";
import type { EligibilityResponse } from "@/types";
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
  StatusBadge,
} from "@/components/ui/primitives";

const schema = z.object({
  monthly_income: z.coerce.number().positive("Monthly income must be > 0"),
  existing_monthly_emi: z.coerce.number().min(0),
  monthly_expenses: z.coerce.number().min(0),
  credit_score: z.coerce.number().int().min(300).max(900),
  employment_type: z.enum(["salaried", "self_employed", "business_owner", "freelancer", "student"]),
  employment_duration_months: z.coerce.number().int().min(0).max(600),
  requested_loan_amount: z.coerce.number().positive(),
  loan_tenure_months: z.coerce.number().int().min(1).max(480),
  interest_rate: z.coerce.number().min(0).max(60),
});

type FormValues = z.infer<typeof schema>;

export function EligibilityAnalyzerView() {
  const [result, setResult] = useState<EligibilityResponse | null>(null);
  const [loading, setLoading] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      monthly_income: 7500,
      existing_monthly_emi: 500,
      monthly_expenses: 2400,
      credit_score: 720,
      employment_type: "salaried",
      employment_duration_months: 42,
      requested_loan_amount: 30000,
      loan_tenure_months: 36,
      interest_rate: 9.5,
    },
  });

  const onSubmit = async (values: FormValues) => {
    setLoading(true);
    try {
      const res = await api.post<EligibilityResponse>("/eligibility/check", values, false);
      setResult(res);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to analyze eligibility");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
      {/* Input Form */}
      <Card className="lg:col-span-5">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Activity className="h-4 w-4 text-[#2563EB]" /> Borrower Financial Inputs
          </CardTitle>
          <CardDescription>
            Simulate affordability, repayment burden, and AI-estimated default risk.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-3.5">
            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-1">
                <Label>Monthly Income ($)</Label>
                <Input type="number" step="100" {...register("monthly_income")} />
                {errors.monthly_income && <p className="text-[11px] text-[#DC2626]">{errors.monthly_income.message}</p>}
              </div>
              <div className="space-y-1">
                <Label>Monthly Expenses ($)</Label>
                <Input type="number" step="50" {...register("monthly_expenses")} />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-1">
                <Label>Existing Monthly EMI ($)</Label>
                <Input type="number" step="50" {...register("existing_monthly_emi")} />
              </div>
              <div className="space-y-1">
                <Label>Credit Score (300–900)</Label>
                <Input type="number" min={300} max={900} {...register("credit_score")} />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-1">
                <Label>Employment Type</Label>
                <SelectInput {...register("employment_type")}>
                  <option value="salaried">Salaried</option>
                  <option value="self_employed">Self-Employed</option>
                  <option value="business_owner">Business Owner</option>
                  <option value="freelancer">Freelancer</option>
                  <option value="student">Student</option>
                </SelectInput>
              </div>
              <div className="space-y-1">
                <Label>Employment Duration (mo)</Label>
                <Input type="number" min={0} {...register("employment_duration_months")} />
              </div>
            </div>

            <div className="grid grid-cols-3 gap-3">
              <div className="space-y-1">
                <Label>Loan Amount ($)</Label>
                <Input type="number" step="500" {...register("requested_loan_amount")} />
              </div>
              <div className="space-y-1">
                <Label>Tenure (mo)</Label>
                <Input type="number" min={1} {...register("loan_tenure_months")} />
              </div>
              <div className="space-y-1">
                <Label>Rate (% p.a.)</Label>
                <Input type="number" step="0.25" {...register("interest_rate")} />
              </div>
            </div>

            <Button type="submit" variant="secondary" className="w-full" disabled={loading}>
              {loading ? "Analyzing Profile..." : "Analyze Eligibility & AI Risk"}
            </Button>
          </form>
        </CardContent>
      </Card>

      {/* Output Panel */}
      <div className="space-y-4 lg:col-span-7">
        {!result ? (
          <Card className="flex h-full min-h-[340px] items-center justify-center p-8 text-center">
            <div className="max-w-md space-y-2">
              <ShieldAlert className="mx-auto h-10 w-10 text-[#2563EB]" />
              <h3 className="text-base font-semibold">Run an Indicative Affordability Check</h3>
              <p className="text-xs text-muted-foreground">
                Submit borrower financials on the left to compute DTI, Loan-to-Income, disposable
                surplus, and explainable ML credit risk estimates.
              </p>
            </div>
          </Card>
        ) : (
          <>
            <Card>
              <CardHeader className="flex flex-row items-center justify-between">
                <div>
                  <CardTitle>Financial Profile &amp; Affordability Summary</CardTitle>
                  <CardDescription>Indicative educational assessment (not a binding credit offer)</CardDescription>
                </div>
                <StatusBadge status={result.indicative_status} />
              </CardHeader>
              <CardContent className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                <div className="rounded-xl bg-muted/60 p-3">
                  <p className="text-[11px] text-muted-foreground">Estimated Monthly EMI</p>
                  <p className="mt-0.5 font-mono text-lg font-bold text-[#2563EB]">
                    {formatCurrency(result.estimated_emi)}
                  </p>
                </div>
                <div className="rounded-xl bg-muted/60 p-3">
                  <p className="text-[11px] text-muted-foreground">Existing DTI Ratio</p>
                  <p className="mt-0.5 font-mono text-lg font-bold">
                    {(Number(result.debt_to_income_ratio) * 100).toFixed(1)}%
                  </p>
                </div>
                <div className="rounded-xl bg-muted/60 p-3">
                  <p className="text-[11px] text-muted-foreground">Total Repayment Burden</p>
                  <p className="mt-0.5 font-mono text-lg font-bold">
                    {result.repayment_burden_percent}%
                  </p>
                </div>
                <div className="rounded-xl bg-muted/60 p-3">
                  <p className="text-[11px] text-muted-foreground">Pre-Loan Disposable</p>
                  <p className="mt-0.5 font-mono text-lg font-bold">
                    {formatCurrency(result.disposable_monthly_income)}
                  </p>
                </div>
                <div className="rounded-xl bg-muted/60 p-3">
                  <p className="text-[11px] text-muted-foreground">Post-EMI Monthly Surplus</p>
                  <p
                    className={`mt-0.5 font-mono text-lg font-bold ${
                      Number(result.post_emi_surplus) > 0 ? "text-[#16A34A]" : "text-[#DC2626]"
                    }`}
                  >
                    {formatCurrency(result.post_emi_surplus)}
                  </p>
                </div>
                <div className="rounded-xl bg-muted/60 p-3">
                  <p className="text-[11px] text-muted-foreground">Loan-to-Income</p>
                  <p className="mt-0.5 font-mono text-lg font-bold">
                    {Number(result.loan_to_income_ratio).toFixed(2)}x
                  </p>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between">
                <div>
                  <CardTitle>AI Credit Risk Estimate</CardTitle>
                  <CardDescription>Model: {result.risk_assessment.model_name}</CardDescription>
                </div>
                <div className="flex items-center gap-2">
                  <span className="font-mono text-lg font-bold">
                    {(result.risk_assessment.default_probability * 100).toFixed(1)}%
                  </span>
                  <StatusBadge status={result.risk_assessment.risk_category} />
                </div>
              </CardHeader>
              <CardContent className="space-y-4">
                <p className="text-xs leading-relaxed text-muted-foreground">
                  {result.risk_assessment.risk_explanation}
                </p>

                <div className="space-y-2">
                  <p className="text-xs font-semibold">Explainability — Contributing Factors</p>
                  {result.risk_assessment.contributing_factors.map((f, idx) => (
                    <div
                      key={idx}
                      className="flex items-start justify-between gap-3 rounded-xl border border-border p-2.5 text-xs"
                    >
                      <div>
                        <p className="font-semibold">{f.factor}</p>
                        <p className="text-muted-foreground">{f.detail}</p>
                      </div>
                      <StatusBadge
                        status={
                          f.impact === "increases_risk"
                            ? "high"
                            : f.impact === "reduces_risk"
                            ? "low"
                            : "medium"
                        }
                      />
                    </div>
                  ))}
                </div>

                {result.financial_warnings.length > 0 && (
                  <div className="space-y-1.5 rounded-xl border border-amber-200 bg-amber-50/70 p-3 text-xs text-amber-900 dark:border-amber-900 dark:bg-amber-950/30 dark:text-amber-200">
                    <p className="flex items-center gap-1.5 font-semibold">
                      <AlertTriangle className="h-3.5 w-3.5" /> Important Financial Warnings
                    </p>
                    <ul className="list-disc space-y-1 pl-4">
                      {result.financial_warnings.map((w, i) => (
                        <li key={i}>{w}</li>
                      ))}
                    </ul>
                  </div>
                )}

                <div className="space-y-1.5 rounded-xl border border-border bg-muted/40 p-3 text-xs">
                  <p className="flex items-center gap-1.5 font-semibold">
                    <CheckCircle2 className="h-3.5 w-3.5 text-[#2563EB]" /> Suggested Manual Verification Steps
                  </p>
                  <ul className="list-disc space-y-1 pl-4 text-muted-foreground">
                    {result.verification_steps.map((s, i) => (
                      <li key={i}>{s}</li>
                    ))}
                  </ul>
                </div>

                <AlertBanner variant="info" title="Educational Notice" description={result.disclaimer} />
              </CardContent>
            </Card>
          </>
        )}
      </div>
    </div>
  );
}
