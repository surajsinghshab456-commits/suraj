"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import {
  ArrowLeft,
  CheckCircle2,
  Clock,
  MessageSquarePlus,
  RefreshCw,
  ShieldAlert,
  Wallet,
} from "lucide-react";
import { toast } from "sonner";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/hooks/useAuth";
import { api } from "@/services/api";
import { formatCurrency, formatDate, formatLabel } from "@/lib/utils";
import type {
  ApplicationNote,
  ApplicationStatus,
  CreditRiskAssessment,
  Loan,
  LoanApplication,
} from "@/types";
import {
  AlertBanner,
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  SelectInput,
  Skeleton,
  StatusBadge,
  Textarea,
} from "@/components/ui/primitives";

export default function ApplicationDetailPage() {
  const params = useParams();
  const router = useRouter();
  const { user } = useAuth();
  const appId = Number(params?.id);

  const [app, setApp] = useState<LoanApplication | null>(null);
  const [notes, setNotes] = useState<ApplicationNote[]>([]);
  const [riskHistory, setRiskHistory] = useState<CreditRiskAssessment[]>([]);
  const [linkedLoan, setLinkedLoan] = useState<Loan | null>(null);
  const [loading, setLoading] = useState(true);

  const [newStatus, setNewStatus] = useState<ApplicationStatus>("under_review");
  const [statusNote, setStatusNote] = useState("");
  const [updatingStatus, setUpdatingStatus] = useState(false);

  const [noteText, setNoteText] = useState("");
  const [recommendation, setRecommendation] = useState("recommend_review");
  const [isInternal, setIsInternal] = useState(true);
  const [addingNote, setAddingNote] = useState(false);
  const [runningRisk, setRunningRisk] = useState(false);

  const loadAll = useCallback(async () => {
    if (!appId) return;
    setLoading(true);
    try {
      const [appData, notesData, riskData, loansData] = await Promise.all([
        api.get<LoanApplication>(`/applications/${appId}`),
        api.get<ApplicationNote[]>(`/applications/${appId}/notes`),
        api.get<CreditRiskAssessment[]>(`/credit-risk/${appId}`),
        api.get<Loan[]>("/loans"),
      ]);
      setApp(appData);
      setNewStatus(appData.status);
      setNotes(notesData);
      setRiskHistory(riskData);
      setLinkedLoan(loansData.find((l) => l.application_id === appId) || null);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to load application");
    } finally {
      setLoading(false);
    }
  }, [appId]);

  useEffect(() => {
    if (user) {
      loadAll();
    }
  }, [user, loadAll]);

  const handleRerunRisk = async () => {
    setRunningRisk(true);
    try {
      await api.post<CreditRiskAssessment>("/credit-risk/assess", { application_id: appId });
      toast.success("AI credit risk assessment updated");
      await loadAll();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to run risk assessment");
    } finally {
      setRunningRisk(false);
    }
  };

  const handleStatusUpdate = async () => {
    setUpdatingStatus(true);
    try {
      await api.patch(`/applications/${appId}/status`, {
        status: newStatus,
        note: statusNote,
      });
      toast.success(`Status updated to ${formatLabel(newStatus)}`);
      setStatusNote("");
      await loadAll();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to update status");
    } finally {
      setUpdatingStatus(false);
    }
  };

  const handleAddNote = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!noteText.trim()) return;
    setAddingNote(true);
    try {
      await api.post(`/applications/${appId}/notes`, {
        note: noteText,
        recommendation,
        is_internal: isInternal,
      });
      toast.success("Review note saved");
      setNoteText("");
      await loadAll();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to add note");
    } finally {
      setAddingNote(false);
    }
  };

  const latestRisk = riskHistory[0] || app?.latest_risk;
  const isStaff = user?.role === "admin" || user?.role === "loan_officer";

  return (
    <AppShell
      title={app ? `Application ${app.application_number}` : "Application Details"}
      subtitle="Borrower financials, AI credit risk explainability, status timeline, and review notes"
    >
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <Button variant="outline" size="sm" onClick={() => router.back()}>
            <ArrowLeft className="h-3.5 w-3.5" /> Back
          </Button>
          {linkedLoan && (
            <Link href={`/loans/${linkedLoan.id}`}>
              <Button variant="secondary" size="sm">
                <Wallet className="h-3.5 w-3.5" /> View Disbursed Loan ({linkedLoan.loan_number})
              </Button>
            </Link>
          )}
        </div>

        {loading ? (
          <div className="space-y-4">
            <Skeleton className="h-40 w-full" />
            <Skeleton className="h-72 w-full" />
          </div>
        ) : !app ? (
          <AlertBanner
            variant="danger"
            title="Application Not Found"
            description="You do not have permission or the application does not exist."
          />
        ) : (
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
            {/* Left column */}
            <div className="space-y-6 lg:col-span-7">
              <Card>
                <CardHeader className="flex flex-row items-start justify-between">
                  <div>
                    <CardTitle>{app.applicant_name}</CardTitle>
                    <CardDescription>
                      {app.loan_product_name || formatLabel(app.loan_type)} • Submitted{" "}
                      {formatDate(app.created_at)}
                    </CardDescription>
                  </div>
                  <StatusBadge status={app.status} />
                </CardHeader>
                <CardContent className="space-y-5">
                  <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                    <div className="rounded-xl bg-muted/60 p-3">
                      <p className="text-[11px] text-muted-foreground">Requested Amount</p>
                      <p className="font-mono text-base font-bold text-[#2563EB]">
                        {formatCurrency(app.requested_amount)}
                      </p>
                    </div>
                    <div className="rounded-xl bg-muted/60 p-3">
                      <p className="text-[11px] text-muted-foreground">Tenure</p>
                      <p className="font-mono text-base font-bold">{app.requested_tenure_months} mo</p>
                    </div>
                    <div className="rounded-xl bg-muted/60 p-3">
                      <p className="text-[11px] text-muted-foreground">Interest Rate</p>
                      <p className="font-mono text-base font-bold">{app.interest_rate}%</p>
                    </div>
                    <div className="rounded-xl bg-muted/60 p-3">
                      <p className="text-[11px] text-muted-foreground">Credit Score</p>
                      <p className="font-mono text-base font-bold">{app.credit_score}</p>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 gap-4 border-t border-border pt-4 text-xs sm:grid-cols-2">
                    <div className="space-y-1.5">
                      <p className="font-semibold text-foreground">Personal Details</p>
                      <p className="text-muted-foreground">Email: {app.applicant_email}</p>
                      <p className="text-muted-foreground">Phone: {app.applicant_phone}</p>
                      <p className="text-muted-foreground">Age: {app.age} years</p>
                      <p className="text-muted-foreground">
                        Residential Status: {formatLabel(app.residential_status)}
                      </p>
                      <p className="text-muted-foreground">
                        Assigned Officer: {app.assigned_officer_name || "Unassigned"}
                      </p>
                    </div>
                    <div className="space-y-1.5">
                      <p className="font-semibold text-foreground">Financial Snapshot</p>
                      <p className="text-muted-foreground">
                        Monthly Income: <span className="font-mono text-foreground">{formatCurrency(app.monthly_income)}</span>
                      </p>
                      <p className="text-muted-foreground">
                        Monthly Expenses: <span className="font-mono text-foreground">{formatCurrency(app.monthly_expenses)}</span>
                      </p>
                      <p className="text-muted-foreground">
                        Existing EMI: <span className="font-mono text-foreground">{formatCurrency(app.existing_monthly_emi)}</span>
                      </p>
                      <p className="text-muted-foreground">
                        Employment: {formatLabel(app.employment_type)} ({app.employment_duration_months} mo)
                      </p>
                      <p className="text-muted-foreground">Purpose: {app.purpose || "—"}</p>
                    </div>
                  </div>
                </CardContent>
              </Card>

              {/* Status Timeline */}
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Clock className="h-4 w-4 text-[#2563EB]" /> Application Status Timeline
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <ol className="relative space-y-4 border-l border-border pl-5">
                    {(app.status_history || []).map((item, idx) => (
                      <li key={idx} className="relative">
                        <span className="absolute -left-[25px] top-1 flex h-3 w-3 rounded-full bg-[#2563EB]" />
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <StatusBadge status={item.status} />
                          <span className="text-[11px] text-muted-foreground">
                            {formatDate(item.timestamp)} • {item.changed_by}
                          </span>
                        </div>
                        <p className="mt-1 text-xs text-muted-foreground">{item.note}</p>
                      </li>
                    ))}
                  </ol>
                </CardContent>
              </Card>

              {/* Officer Notes */}
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <MessageSquarePlus className="h-4 w-4 text-[#2563EB]" /> Review Notes &amp; Recommendations
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  {isStaff && (
                    <form onSubmit={handleAddNote} className="space-y-3 rounded-xl border border-border bg-muted/30 p-3.5">
                      <Textarea
                        placeholder="Add underwriting verification note or recommendation..."
                        value={noteText}
                        onChange={(e) => setNoteText(e.target.value)}
                      />
                      <div className="flex flex-wrap items-center justify-between gap-3">
                        <div className="flex items-center gap-2">
                          <SelectInput
                            value={recommendation}
                            onChange={(e) => setRecommendation(e.target.value)}
                            className="h-9 w-48 text-xs"
                          >
                            <option value="recommend_review">Recommend Further Review</option>
                            <option value="recommend_documents">Recommend Doc Request</option>
                            <option value="recommend_approve">Recommend Approval</option>
                            <option value="recommend_reject">Recommend Rejection</option>
                          </SelectInput>
                          <label className="flex items-center gap-1.5 text-xs">
                            <input
                              type="checkbox"
                              checked={isInternal}
                              onChange={(e) => setIsInternal(e.target.checked)}
                            />
                            Internal only
                          </label>
                        </div>
                        <Button type="submit" size="sm" variant="secondary" disabled={addingNote}>
                          {addingNote ? "Saving..." : "Add Note"}
                        </Button>
                      </div>
                    </form>
                  )}

                  {notes.length === 0 ? (
                    <p className="text-xs text-muted-foreground">No review notes recorded yet.</p>
                  ) : (
                    <div className="space-y-2.5">
                      {notes.map((n) => (
                        <div key={n.id} className="rounded-xl border border-border p-3 text-xs">
                          <div className="flex items-center justify-between">
                            <span className="font-semibold">
                              {n.author_name} ({formatLabel(n.author_role)})
                            </span>
                            <span className="text-[11px] text-muted-foreground">
                              {formatDate(n.created_at)}
                            </span>
                          </div>
                          {n.recommendation && (
                            <p className="mt-1 text-[11px] font-medium text-[#2563EB]">
                              {formatLabel(n.recommendation)}
                            </p>
                          )}
                          <p className="mt-1 text-muted-foreground">{n.note}</p>
                        </div>
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>
            </div>

            {/* Right column: AI Risk & Status Actions */}
            <div className="space-y-6 lg:col-span-5">
              {isStaff && (
                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <CheckCircle2 className="h-4 w-4 text-[#16A34A]" /> Workflow Decision Control
                    </CardTitle>
                    <CardDescription>
                      Manual underwriting decision (AI model never auto-approves or auto-rejects)
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-3">
                    <SelectInput
                      value={newStatus}
                      onChange={(e) => setNewStatus(e.target.value as ApplicationStatus)}
                    >
                      <option value="submitted">Submitted</option>
                      <option value="under_review">Under Review</option>
                      <option value="documents_required">Documents Required</option>
                      <option value="approved">Approved</option>
                      <option value="rejected">Rejected</option>
                      {user?.role === "admin" && <option value="disbursed">Disbursed (Create Active Loan)</option>}
                      {user?.role === "admin" && <option value="closed">Closed</option>}
                    </SelectInput>
                    <Textarea
                      placeholder="Enter reason or audit note for status transition..."
                      value={statusNote}
                      onChange={(e) => setStatusNote(e.target.value)}
                    />
                    <Button
                      className="w-full"
                      variant="primary"
                      onClick={handleStatusUpdate}
                      disabled={updatingStatus}
                    >
                      {updatingStatus ? "Updating..." : "Update Application Status"}
                    </Button>
                  </CardContent>
                </Card>
              )}

              <Card>
                <CardHeader className="flex flex-row items-start justify-between gap-2">
                  <div>
                    <CardTitle className="flex items-center gap-2">
                      <ShieldAlert className="h-4 w-4 text-[#2563EB]" /> AI Credit Risk Assessment
                    </CardTitle>
                    <CardDescription>
                      {latestRisk ? `Model: ${latestRisk.model_name}` : "No assessment yet"}
                    </CardDescription>
                  </div>
                  {isStaff && (
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={handleRerunRisk}
                      disabled={runningRisk}
                    >
                      <RefreshCw className={`h-3.5 w-3.5 ${runningRisk ? "animate-spin" : ""}`} />
                      Re-assess
                    </Button>
                  )}
                </CardHeader>
                <CardContent className="space-y-4">
                  {latestRisk ? (
                    <>
                      <div className="flex items-center justify-between rounded-xl bg-muted/60 p-4">
                        <div>
                          <p className="text-xs text-muted-foreground">Estimated Default Probability</p>
                          <p className="font-mono text-3xl font-bold">
                            {(latestRisk.default_probability * 100).toFixed(1)}%
                          </p>
                        </div>
                        <StatusBadge status={latestRisk.risk_category} />
                      </div>

                      <div className="grid grid-cols-2 gap-3 text-xs">
                        <div className="rounded-xl border border-border p-3">
                          <p className="text-muted-foreground">Debt-to-Income</p>
                          <p className="font-mono text-base font-semibold">
                            {(Number(latestRisk.debt_to_income_ratio) * 100).toFixed(1)}%
                          </p>
                        </div>
                        <div className="rounded-xl border border-border p-3">
                          <p className="text-muted-foreground">Loan-to-Income</p>
                          <p className="font-mono text-base font-semibold">
                            {Number(latestRisk.loan_to_income_ratio).toFixed(2)}x
                          </p>
                        </div>
                      </div>

                      <p className="text-xs leading-relaxed text-muted-foreground">
                        {latestRisk.risk_explanation}
                      </p>

                      <div className="space-y-2">
                        <p className="text-xs font-semibold">Key Contributing Factors</p>
                        {latestRisk.contributing_factors.map((f, idx) => (
                          <div key={idx} className="rounded-xl border border-border p-2.5 text-xs">
                            <div className="flex items-center justify-between">
                              <span className="font-semibold">{f.factor}</span>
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
                            <p className="mt-1 text-muted-foreground">{f.detail}</p>
                          </div>
                        ))}
                      </div>

                      <div className="space-y-1 rounded-xl bg-muted/40 p-3 text-xs">
                        <p className="font-semibold">Suggested Manual Review Actions</p>
                        <ul className="list-disc space-y-1 pl-4 text-muted-foreground">
                          {latestRisk.suggested_actions.map((a, idx) => (
                            <li key={idx}>{a}</li>
                          ))}
                        </ul>
                      </div>
                    </>
                  ) : (
                    <p className="text-xs text-muted-foreground">Run AI risk assessment to inspect score.</p>
                  )}
                </CardContent>
              </Card>
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}
