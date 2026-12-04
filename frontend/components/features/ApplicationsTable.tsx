"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { ArrowUpDown, ChevronLeft, ChevronRight, ExternalLink, Search } from "lucide-react";
import { api } from "@/services/api";
import { formatCurrency, formatDate, formatLabel } from "@/lib/utils";
import type { PaginatedApplications } from "@/types";
import {
  Button,
  Card,
  CardContent,
  EmptyState,
  Input,
  SelectInput,
  Skeleton,
  StatusBadge,
} from "@/components/ui/primitives";

export function ApplicationsTable({
  assignedToMe = false,
  defaultStatus = "",
}: {
  assignedToMe?: boolean;
  defaultStatus?: string;
}) {
  const [data, setData] = useState<PaginatedApplications | null>(null);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState(defaultStatus);
  const [loanType, setLoanType] = useState("");
  const [sortBy, setSortBy] = useState("created_at");
  const [sortOrder, setSortOrder] = useState<"asc" | "desc">("desc");
  const [page, setPage] = useState(1);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams({
        page: String(page),
        page_size: "10",
        sort_by: sortBy,
        sort_order: sortOrder,
      });
      if (search.trim()) params.set("search", search.trim());
      if (statusFilter) params.set("status", statusFilter);
      if (loanType) params.set("loan_type", loanType);
      if (assignedToMe) params.set("assigned_to_me", "true");

      const res = await api.get<PaginatedApplications>(`/applications?${params.toString()}`);
      setData(res);
    } catch {
      setData({ items: [], total: 0, page: 1, page_size: 10, total_pages: 1 });
    } finally {
      setLoading(false);
    }
  }, [page, sortBy, sortOrder, search, statusFilter, loanType, assignedToMe]);

  useEffect(() => {
    load();
  }, [load]);

  const toggleSort = (col: string) => {
    if (sortBy === col) {
      setSortOrder((prev) => (prev === "asc" ? "desc" : "asc"));
    } else {
      setSortBy(col);
      setSortOrder("desc");
    }
    setPage(1);
  };

  return (
    <Card>
      <CardContent className="space-y-4 p-5">
        {/* Filters */}
        <div className="grid grid-cols-1 gap-3 md:grid-cols-4">
          <div className="relative md:col-span-2">
            <Search className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
            <Input
              className="pl-9"
              placeholder="Search by application #, applicant name, or email..."
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
            />
          </div>
          <SelectInput
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value);
              setPage(1);
            }}
          >
            <option value="">All Statuses</option>
            <option value="submitted">Submitted</option>
            <option value="under_review">Under Review</option>
            <option value="documents_required">Documents Required</option>
            <option value="approved">Approved</option>
            <option value="rejected">Rejected</option>
            <option value="disbursed">Disbursed</option>
            <option value="closed">Closed</option>
          </SelectInput>
          <SelectInput
            value={loanType}
            onChange={(e) => {
              setLoanType(e.target.value);
              setPage(1);
            }}
          >
            <option value="">All Loan Types</option>
            <option value="personal">Personal Loan</option>
            <option value="home">Home Loan</option>
            <option value="education">Education Loan</option>
            <option value="business">Business Loan</option>
            <option value="vehicle">Vehicle Loan</option>
          </SelectInput>
        </div>

        {/* Table */}
        {loading ? (
          <div className="space-y-2">
            {Array.from({ length: 6 }).map((_, i) => (
              <Skeleton key={i} className="h-12 w-full" />
            ))}
          </div>
        ) : !data || data.items.length === 0 ? (
          <EmptyState
            title="No matching loan applications"
            description="Adjust your search query or filters to inspect other applications."
          />
        ) : (
          <>
            <div className="overflow-x-auto rounded-xl border border-border">
              <table className="w-full text-left text-xs">
                <thead className="bg-muted/80 text-muted-foreground">
                  <tr>
                    <th className="px-4 py-3 font-semibold">Application #</th>
                    <th className="px-4 py-3 font-semibold">Applicant</th>
                    <th className="px-4 py-3 font-semibold">Loan Type</th>
                    <th
                      className="cursor-pointer px-4 py-3 font-semibold hover:text-foreground"
                      onClick={() => toggleSort("requested_amount")}
                    >
                      <span className="inline-flex items-center gap-1">
                        Amount <ArrowUpDown className="h-3 w-3" />
                      </span>
                    </th>
                    <th
                      className="cursor-pointer px-4 py-3 font-semibold hover:text-foreground"
                      onClick={() => toggleSort("credit_score")}
                    >
                      <span className="inline-flex items-center gap-1">
                        Score <ArrowUpDown className="h-3 w-3" />
                      </span>
                    </th>
                    <th className="px-4 py-3 font-semibold">AI Risk</th>
                    <th
                      className="cursor-pointer px-4 py-3 font-semibold hover:text-foreground"
                      onClick={() => toggleSort("status")}
                    >
                      <span className="inline-flex items-center gap-1">
                        Status <ArrowUpDown className="h-3 w-3" />
                      </span>
                    </th>
                    <th
                      className="cursor-pointer px-4 py-3 font-semibold hover:text-foreground"
                      onClick={() => toggleSort("created_at")}
                    >
                      <span className="inline-flex items-center gap-1">
                        Submitted <ArrowUpDown className="h-3 w-3" />
                      </span>
                    </th>
                    <th className="px-4 py-3 text-right font-semibold">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {data.items.map((app) => (
                    <tr key={app.id} className="hover:bg-muted/40">
                      <td className="px-4 py-3 font-mono font-semibold text-[#2563EB]">
                        <Link href={`/applications/${app.id}`} className="hover:underline">
                          {app.application_number}
                        </Link>
                      </td>
                      <td className="px-4 py-3">
                        <p className="font-medium">{app.applicant_name}</p>
                        <p className="text-[11px] text-muted-foreground">{app.applicant_email}</p>
                      </td>
                      <td className="px-4 py-3">{formatLabel(app.loan_type)}</td>
                      <td className="px-4 py-3 font-mono font-semibold">
                        {formatCurrency(app.requested_amount)}
                      </td>
                      <td className="px-4 py-3 font-mono">{app.credit_score}</td>
                      <td className="px-4 py-3">
                        {app.latest_risk ? (
                          <div className="flex items-center gap-1.5">
                            <StatusBadge status={app.latest_risk.risk_category} />
                            <span className="font-mono text-[11px] text-muted-foreground">
                              {(app.latest_risk.default_probability * 100).toFixed(1)}%
                            </span>
                          </div>
                        ) : (
                          "—"
                        )}
                      </td>
                      <td className="px-4 py-3">
                        <StatusBadge status={app.status} />
                      </td>
                      <td className="px-4 py-3 text-muted-foreground">{formatDate(app.created_at)}</td>
                      <td className="px-4 py-3 text-right">
                        <Link href={`/applications/${app.id}`}>
                          <Button variant="outline" size="sm">
                            Review <ExternalLink className="h-3 w-3" />
                          </Button>
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Pagination */}
            <div className="flex items-center justify-between text-xs text-muted-foreground">
              <span>
                Showing page {data.page} of {data.total_pages} ({data.total} total applications)
              </span>
              <div className="flex items-center gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  disabled={page <= 1}
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                >
                  <ChevronLeft className="h-3.5 w-3.5" /> Prev
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  disabled={page >= data.total_pages}
                  onClick={() => setPage((p) => p + 1)}
                >
                  Next <ChevronRight className="h-3.5 w-3.5" />
                </Button>
              </div>
            </div>
          </>
        )}
      </CardContent>
    </Card>
  );
}
