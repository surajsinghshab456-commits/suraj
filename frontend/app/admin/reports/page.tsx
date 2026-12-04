"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Download, FileBarChart2, FileSpreadsheet } from "lucide-react";
import { toast } from "sonner";
import { AppShell } from "@/components/AppShell";
import { api } from "@/services/api";
import {
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  SelectInput,
  Skeleton,
} from "@/components/ui/primitives";

const REPORT_OPTIONS = [
  { value: "monthly_applications", label: "Monthly Loan Application Report" },
  { value: "loan_approval", label: "Loan Approval Report" },
  { value: "rejection", label: "Rejection Report" },
  { value: "credit_risk", label: "Credit Risk Report" },
  { value: "repayment", label: "Repayment Report" },
  { value: "outstanding", label: "Outstanding Loan Report" },
  { value: "customer_statement", label: "Customer Loan Statement" },
  { value: "portfolio_performance", label: "Portfolio Performance Report" },
];

interface ReportPreview {
  title: string;
  headers: string[];
  rows: Array<Array<string | number>>;
  observations: string[];
}

export default function AdminReportsPage() {
  const [reportType, setReportType] = useState("monthly_applications");
  const [preview, setPreview] = useState<ReportPreview | null>(null);
  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState<string | null>(null);

  const loadPreview = useCallback(async () => {
    setLoading(true);
    try {
      const data = await api.get<ReportPreview>(`/reports/preview?report_type=${reportType}`);
      setPreview(data);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to load report preview");
    } finally {
      setLoading(false);
    }
  }, [reportType]);

  useEffect(() => {
    loadPreview();
  }, [loadPreview]);

  const handleExport = async (fmt: "pdf" | "csv" | "xlsx") => {
    setExporting(fmt);
    try {
      const blob = await api.downloadBlob(`/reports/export?report_type=${reportType}&format=${fmt}`);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `loanwise_${reportType}.${fmt}`;
      a.click();
      URL.revokeObjectURL(url);
      toast.success(`Exported ${fmt.toUpperCase()} report`);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Export failed");
    } finally {
      setExporting(null);
    }
  };

  return (
    <AppShell
      allowedRoles={["admin", "loan_officer"]}
      title="Financial Reports & Exports"
      subtitle="Generate database-backed PDF, CSV, and Excel reports with LoanWise AI branding"
    >
      <div className="space-y-6">
        <Card>
          <CardContent className="flex flex-col justify-between gap-4 p-5 md:flex-row md:items-center">
            <div className="w-full max-w-md space-y-1">
              <p className="text-xs font-semibold text-muted-foreground">Select Report Template</p>
              <SelectInput value={reportType} onChange={(e) => setReportType(e.target.value)}>
                {REPORT_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </SelectInput>
            </div>
            <div className="flex flex-wrap gap-2">
              <Button
                variant="secondary"
                onClick={() => handleExport("pdf")}
                disabled={exporting !== null}
              >
                <Download className="h-4 w-4" /> {exporting === "pdf" ? "Generating PDF..." : "Export PDF"}
              </Button>
              <Button
                variant="outline"
                onClick={() => handleExport("csv")}
                disabled={exporting !== null}
              >
                <FileBarChart2 className="h-4 w-4" /> Export CSV
              </Button>
              <Button
                variant="outline"
                onClick={() => handleExport("xlsx")}
                disabled={exporting !== null}
              >
                <FileSpreadsheet className="h-4 w-4" /> Export Excel
              </Button>
            </div>
          </CardContent>
        </Card>

        {loading ? (
          <Skeleton className="h-80 w-full" />
        ) : preview ? (
          <Card>
            <CardHeader>
              <CardTitle>{preview.title}</CardTitle>
              <CardDescription>{preview.rows.length} record(s) retrieved from database</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="max-h-96 overflow-auto rounded-xl border border-border">
                <table className="w-full text-left text-xs">
                  <thead className="sticky top-0 bg-[#111827] text-white">
                    <tr>
                      {preview.headers.map((h) => (
                        <th key={h} className="px-4 py-2.5 font-semibold">
                          {h}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border">
                    {preview.rows.slice(0, 50).map((row, rIdx) => (
                      <tr key={rIdx} className="hover:bg-muted/40">
                        {row.map((cell, cIdx) => (
                          <td key={cIdx} className="px-4 py-2">
                            {String(cell)}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {preview.observations.length > 0 && (
                <div className="rounded-xl border border-border bg-muted/40 p-4 text-xs">
                  <p className="mb-1.5 font-semibold">Automated Financial Observations</p>
                  <ul className="list-disc space-y-1 pl-4 text-muted-foreground">
                    {preview.observations.map((obs, i) => (
                      <li key={i}>{obs}</li>
                    ))}
                  </ul>
                </div>
              )}
            </CardContent>
          </Card>
        ) : null}
      </div>
    </AppShell>
  );
}
