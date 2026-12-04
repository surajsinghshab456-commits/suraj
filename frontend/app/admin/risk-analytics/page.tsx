"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ShieldAlert } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { api } from "@/services/api";
import { formatCurrency, formatLabel } from "@/lib/utils";
import {
  AlertBanner,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  Skeleton,
  StatusBadge,
} from "@/components/ui/primitives";

interface PortfolioRiskData {
  total_assessed: number;
  average_default_probability: number;
  counts: { low: number; medium: number; high: number };
  top_risk_applications: Array<{
    application_id: number;
    application_number: string;
    applicant_name: string;
    loan_type: string;
    requested_amount: number;
    default_probability: number;
    risk_category: string;
    status: string;
  }>;
  model_metadata: {
    selected_model: string;
    dataset_size: number;
    train_size: number;
    test_size: number;
    default_rate: number;
    model_comparison: Record<
      string,
      {
        accuracy: number;
        precision: number;
        recall: number;
        f1_score: number;
        roc_auc: number;
        confusion_matrix: { tn: number; fp: number; fn: number; tp: number };
      }
    >;
    feature_importances: Array<{ feature: string; importance: number }>;
    limitations: string[];
  };
}

export default function AdminRiskAnalyticsPage() {
  const [data, setData] = useState<PortfolioRiskData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get<PortfolioRiskData>("/credit-risk/portfolio/summary")
      .then(setData)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  return (
    <AppShell
      allowedRoles={["admin", "loan_officer"]}
      title="AI Credit Risk Analytics"
      subtitle="Model evaluation metrics, feature importances, portfolio risk distribution, and limitations"
    >
      {loading ? (
        <div className="space-y-4">
          <Skeleton className="h-32 w-full" />
          <Skeleton className="h-80 w-full" />
        </div>
      ) : !data ? (
        <AlertBanner
          variant="danger"
          title="Unable to load risk analytics"
          description="Verify backend ML model metadata is accessible."
        />
      ) : (
        <div className="space-y-6">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-4">
            <Card>
              <CardContent className="p-5">
                <p className="text-xs text-muted-foreground">Applications Assessed</p>
                <p className="mt-1 font-mono text-2xl font-bold">{data.total_assessed}</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-5">
                <p className="text-xs text-muted-foreground">Avg Default Probability</p>
                <p className="mt-1 font-mono text-2xl font-bold text-[#2563EB]">
                  {(data.average_default_probability * 100).toFixed(1)}%
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-5">
                <p className="text-xs text-muted-foreground">Low / Medium Risk</p>
                <p className="mt-1 font-mono text-2xl font-bold text-[#16A34A]">
                  {data.counts.low} / {data.counts.medium}
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-5">
                <p className="text-xs text-muted-foreground">High Risk (&gt;50%)</p>
                <p className="mt-1 font-mono text-2xl font-bold text-[#DC2626]">
                  {data.counts.high}
                </p>
              </CardContent>
            </Card>
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
            {/* Model Comparison */}
            <Card className="lg:col-span-7">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <ShieldAlert className="h-4 w-4 text-[#2563EB]" /> Scikit-learn Model Comparison
                </CardTitle>
                <CardDescription>
                  Selected model: <strong>{formatLabel(data.model_metadata.selected_model)}</strong>{" "}
                  ({data.model_metadata.dataset_size} synthetic records, 80/20 stratified split)
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="overflow-x-auto rounded-xl border border-border">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-muted/80 text-muted-foreground">
                      <tr>
                        <th className="px-3 py-2.5 font-semibold">Classifier</th>
                        <th className="px-3 py-2.5 font-semibold">ROC-AUC</th>
                        <th className="px-3 py-2.5 font-semibold">F1</th>
                        <th className="px-3 py-2.5 font-semibold">Precision</th>
                        <th className="px-3 py-2.5 font-semibold">Recall</th>
                        <th className="px-3 py-2.5 font-semibold">Accuracy</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-border font-mono">
                      {Object.entries(data.model_metadata.model_comparison || {}).map(([name, m]) => (
                        <tr
                          key={name}
                          className={
                            name === data.model_metadata.selected_model
                              ? "bg-blue-50/60 dark:bg-blue-950/30"
                              : ""
                          }
                        >
                          <td className="px-3 py-2.5 font-sans font-semibold">
                            {formatLabel(name)}
                            {name === data.model_metadata.selected_model && " (Selected)"}
                          </td>
                          <td className="px-3 py-2.5 font-bold text-[#2563EB]">{m.roc_auc.toFixed(4)}</td>
                          <td className="px-3 py-2.5">{m.f1_score.toFixed(4)}</td>
                          <td className="px-3 py-2.5">{m.precision.toFixed(4)}</td>
                          <td className="px-3 py-2.5">{m.recall.toFixed(4)}</td>
                          <td className="px-3 py-2.5">{m.accuracy.toFixed(4)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <div className="space-y-1.5 rounded-xl border border-amber-200 bg-amber-50/70 p-3.5 text-xs text-amber-900 dark:border-amber-900 dark:bg-amber-950/30 dark:text-amber-200">
                  <p className="font-semibold">Model Limitations &amp; Fairness Safeguards</p>
                  <ul className="list-disc space-y-1 pl-4">
                    {(data.model_metadata.limitations || []).map((lim, i) => (
                      <li key={i}>{lim}</li>
                    ))}
                  </ul>
                </div>
              </CardContent>
            </Card>

            {/* Feature Importances */}
            <Card className="lg:col-span-5">
              <CardHeader>
                <CardTitle>Feature Importance Weights</CardTitle>
                <CardDescription>Top drivers learned from synthetic training data</CardDescription>
              </CardHeader>
              <CardContent className="h-80">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={(data.model_metadata.feature_importances || []).slice(0, 9)}
                    layout="vertical"
                  >
                    <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                    <XAxis type="number" tick={{ fontSize: 10 }} />
                    <YAxis dataKey="feature" type="category" width={130} tick={{ fontSize: 10 }} />
                    <Tooltip />
                    <Bar dataKey="importance" name="Relative Weight" fill="#2563EB" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          </div>

          {/* High-Risk Applications */}
          <Card>
            <CardHeader>
              <CardTitle>Highest Estimated Risk Applications</CardTitle>
              <CardDescription>Prioritized queue for manual loan officer review</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="overflow-x-auto rounded-xl border border-border">
                <table className="w-full text-left text-xs">
                  <thead className="bg-muted/80 text-muted-foreground">
                    <tr>
                      <th className="px-4 py-2.5 font-semibold">Application #</th>
                      <th className="px-4 py-2.5 font-semibold">Applicant</th>
                      <th className="px-4 py-2.5 font-semibold">Category</th>
                      <th className="px-4 py-2.5 font-semibold">Amount</th>
                      <th className="px-4 py-2.5 font-semibold">Default Prob</th>
                      <th className="px-4 py-2.5 font-semibold">Risk</th>
                      <th className="px-4 py-2.5 font-semibold">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border">
                    {data.top_risk_applications.map((item) => (
                      <tr key={item.application_id} className="hover:bg-muted/40">
                        <td className="px-4 py-2.5 font-mono font-semibold text-[#2563EB]">
                          <Link href={`/applications/${item.application_id}`} className="hover:underline">
                            {item.application_number}
                          </Link>
                        </td>
                        <td className="px-4 py-2.5 font-medium">{item.applicant_name}</td>
                        <td className="px-4 py-2.5">{formatLabel(item.loan_type)}</td>
                        <td className="px-4 py-2.5 font-mono">{formatCurrency(item.requested_amount)}</td>
                        <td className="px-4 py-2.5 font-mono font-semibold">
                          {(item.default_probability * 100).toFixed(1)}%
                        </td>
                        <td className="px-4 py-2.5">
                          <StatusBadge status={item.risk_category} />
                        </td>
                        <td className="px-4 py-2.5">
                          <StatusBadge status={item.status} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </AppShell>
  );
}
