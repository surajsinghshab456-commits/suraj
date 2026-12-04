export type UserRole = "admin" | "loan_officer" | "customer";

export type LoanType = "personal" | "home" | "education" | "business" | "vehicle";

export type ApplicationStatus =
  | "submitted"
  | "under_review"
  | "documents_required"
  | "approved"
  | "rejected"
  | "disbursed"
  | "closed";

export type RiskCategory = "low" | "medium" | "high";

export interface CustomerProfile {
  id: number;
  user_id: number;
  age: number;
  phone: string | null;
  residential_status: string;
  employment_type: string;
  employment_duration_months: number;
  monthly_income: number;
  monthly_expenses: number;
  existing_monthly_emi: number;
  credit_score: number;
  address: string | null;
  updated_at: string;
}

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: UserRole;
  phone: string | null;
  is_active: boolean;
  created_at: string;
  customer_profile?: CustomerProfile | null;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface LoanProduct {
  id: number;
  name: string;
  loan_type: LoanType;
  min_amount: number;
  max_amount: number;
  min_interest_rate: number;
  max_interest_rate: number;
  min_tenure_months: number;
  max_tenure_months: number;
  description: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface ContributingFactor {
  factor: string;
  impact: "increases_risk" | "reduces_risk" | "neutral";
  detail: string;
  weight: number;
}

export interface CreditRiskAssessment {
  id?: number;
  application_id?: number | null;
  default_probability: number;
  risk_category: RiskCategory;
  debt_to_income_ratio: number;
  loan_to_income_ratio: number;
  model_name: string;
  contributing_factors: ContributingFactor[];
  risk_explanation: string;
  suggested_actions: string[];
  educational_disclaimer?: string;
  created_at?: string;
}

export interface StatusHistoryItem {
  status: string;
  timestamp: string;
  changed_by: string;
  note: string;
}

export interface LoanApplication {
  id: number;
  application_number: string;
  customer_id: number;
  loan_product_id: number;
  loan_product_name?: string | null;
  assigned_officer_id?: number | null;
  assigned_officer_name?: string | null;
  loan_type: LoanType;
  status: ApplicationStatus;
  status_history: StatusHistoryItem[];
  applicant_name: string;
  applicant_email: string;
  applicant_phone: string;
  age: number;
  employment_type: string;
  residential_status: string;
  monthly_income: number;
  monthly_expenses: number;
  existing_monthly_emi: number;
  employment_duration_months: number;
  credit_score: number;
  requested_amount: number;
  requested_tenure_months: number;
  interest_rate: number;
  purpose: string;
  latest_risk?: CreditRiskAssessment | null;
  created_at: string;
  updated_at: string;
}

export interface PaginatedApplications {
  items: LoanApplication[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface ApplicationNote {
  id: number;
  application_id: number;
  author_id: number;
  author_name?: string | null;
  author_role?: string | null;
  note: string;
  recommendation?: string | null;
  is_internal: boolean;
  created_at: string;
}

export interface AmortizationRow {
  installment_number: number;
  payment_date: string;
  opening_balance: number;
  emi_amount: number;
  principal_component: number;
  interest_component: number;
  closing_balance: number;
}

export interface EMICalculationResponse {
  principal: number;
  annual_interest_rate: number;
  tenure_months: number;
  monthly_emi: number;
  total_interest: number;
  total_repayment: number;
  interest_percentage: number;
  principal_percentage: number;
  schedule: AmortizationRow[];
}

export interface EligibilityResponse {
  debt_to_income_ratio: number;
  total_debt_service_ratio: number;
  estimated_emi: number;
  disposable_monthly_income: number;
  post_emi_surplus: number;
  loan_to_income_ratio: number;
  repayment_burden_percent: number;
  indicative_status: "favorable" | "review_required" | "high_burden";
  risk_assessment: CreditRiskAssessment;
  financial_warnings: string[];
  verification_steps: string[];
  disclaimer: string;
}

export interface Loan {
  id: number;
  loan_number: string;
  application_id: number;
  customer_id: number;
  customer_name?: string | null;
  loan_product_id: number;
  loan_product_name?: string | null;
  loan_type?: string | null;
  principal_amount: number;
  interest_rate: number;
  tenure_months: number;
  monthly_emi: number;
  total_interest_payable: number;
  total_repayment_amount: number;
  outstanding_principal: number;
  outstanding_interest: number;
  status: "active" | "closed" | "defaulted";
  disbursed_at: string;
  next_due_date: string | null;
  overdue_count: number;
}

export interface RepaymentScheduleItem {
  id: number;
  loan_id: number;
  installment_number: number;
  due_date: string;
  opening_balance: number;
  emi_amount: number;
  principal_component: number;
  interest_component: number;
  closing_balance: number;
  paid_amount: number;
  status: "upcoming" | "paid" | "overdue" | "partially_paid";
  paid_at: string | null;
}

export interface Repayment {
  id: number;
  receipt_number: string;
  loan_id: number;
  loan_number?: string | null;
  schedule_id?: number | null;
  customer_id: number;
  customer_name?: string | null;
  amount_paid: number;
  principal_paid: number;
  interest_paid: number;
  payment_date: string;
  payment_method: string;
  notes: string;
  recorded_by_id: number;
}

export interface CustomerSummary {
  user: User;
  total_applications: number;
  approved_applications: number;
  active_loans_count: number;
  total_borrowed: number;
  total_outstanding: number;
  overdue_installments: number;
}

export interface NotificationItem {
  id: number;
  user_id: number;
  title: string;
  message: string;
  category: string;
  link_url: string | null;
  is_read: boolean;
  created_at: string;
}

export interface DashboardSummary {
  total_applications: number;
  approved_loans: number;
  pending_applications: number;
  rejected_applications: number;
  total_loan_disbursed: number;
  total_outstanding_amount: number;
  average_loan_amount: number;
  portfolio_at_risk_amount: number;
  portfolio_at_risk_percent: number;
  active_loans_count: number;
  overdue_loans_count: number;
}

export interface DashboardCharts {
  application_trends: Array<{ month: string; total: number; approved: number; rejected: number; pending: number }>;
  loan_distribution: Array<{ loan_type: string; count: number; amount: number }>;
  approval_analysis: Array<{ status: string; count: number; percentage: number }>;
  repayment_analytics: Array<{ month: string; repaid: number; overdue: number; scheduled: number }>;
  risk_distribution: Array<{ category: string; key: string; count: number }>;
  financial_performance: Array<{
    month: string;
    disbursed: number;
    principal_recovered: number;
    outstanding_principal: number;
  }>;
  insights: Array<{ title: string; severity: string; detail: string }>;
}
