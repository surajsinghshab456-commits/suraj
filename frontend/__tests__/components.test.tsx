import React from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi, beforeEach } from "vitest";
import { AuthProvider } from "@/hooks/useAuth";
import LandingPage from "@/app/page";
import LoginPage from "@/app/login/page";
import { DashboardView } from "@/components/features/DashboardView";
import { api } from "@/services/api";

describe("LoanWise AI Frontend Components", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    localStorage.clear();
  });

  it("renders landing page with navigation and educational disclaimer", () => {
    render(
      <AuthProvider>
        <LandingPage />
      </AuthProvider>
    );
    expect(screen.getByText(/Intelligent Loan Management/i)).toBeInTheDocument();
    expect(screen.getAllByText(/EMI Calculator/i).length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText(/Educational FinTech Simulation/i)).toBeInTheDocument();
  });

  it("validates login form and populates demo credentials", async () => {
    render(
      <AuthProvider>
        <LoginPage />
      </AuthProvider>
    );

    const submitBtn = screen.getByRole("button", { name: /Sign In/i });
    fireEvent.click(submitBtn);

    await waitFor(() => {
      expect(screen.getByText(/Enter a valid email address/i)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: "Admin" }));
    const emailInput = screen.getByLabelText(/Email Address/i) as HTMLInputElement;
    expect(emailInput.value).toBe("admin@loanwise.ai");
  });

  it("renders DashboardView KPIs from mocked API and handles error states", async () => {
    const getSpy = vi.spyOn(api, "get");
    getSpy
      .mockResolvedValueOnce({
        total_applications: 55,
        approved_loans: 28,
        pending_applications: 21,
        rejected_applications: 6,
        total_loan_disbursed: 620000,
        total_outstanding_amount: 480000,
        average_loan_amount: 29523.81,
        portfolio_at_risk_amount: 45000,
        portfolio_at_risk_percent: 9.38,
        active_loans_count: 18,
        overdue_loans_count: 3,
      })
      .mockResolvedValueOnce({
        application_trends: [{ month: "2026-10", total: 10, approved: 6, rejected: 1, pending: 3 }],
        loan_distribution: [{ loan_type: "Personal", count: 12, amount: 180000 }],
        approval_analysis: [{ status: "Approved", count: 28, percentage: 50.9 }],
        repayment_analytics: [{ month: "2026-10", repaid: 15000, overdue: 1200, scheduled: 16200 }],
        risk_distribution: [{ category: "Low Risk", key: "low", count: 30 }],
        financial_performance: [
          { month: "2026-10", disbursed: 120000, principal_recovered: 12000, outstanding_principal: 108000 },
        ],
        insights: [{ title: "Portfolio Concentration", severity: "info", detail: "Balanced portfolio." }],
      });

    render(<DashboardView />);
    await waitFor(() => {
      expect(screen.getByText("55")).toBeInTheDocument();
      expect(screen.getByText("9.38%")).toBeInTheDocument();
      expect(screen.getByText(/Balanced portfolio/i)).toBeInTheDocument();
    });

    // Error state check
    getSpy.mockRejectedValueOnce(new Error("API offline"));
    render(<DashboardView />);
    await waitFor(() => {
      expect(screen.getByText(/Dashboard Unavailable/i)).toBeInTheDocument();
    });
  });
});
