"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { FilePlus2 } from "lucide-react";
import { toast } from "sonner";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/hooks/useAuth";
import { api } from "@/services/api";
import { formatCurrency } from "@/lib/utils";
import type { LoanApplication, LoanProduct } from "@/types";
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
  Textarea,
} from "@/components/ui/primitives";

const applySchema = z.object({
  loan_product_id: z.coerce.number().int().positive("Select a loan product"),
  applicant_name: z.string().min(2),
  applicant_email: z.string().email(),
  applicant_phone: z.string().min(5),
  age: z.coerce.number().int().min(18).max(100),
  employment_type: z.enum(["salaried", "self_employed", "business_owner", "freelancer", "student"]),
  residential_status: z.enum(["owned", "rented", "mortgaged", "living_with_family"]),
  monthly_income: z.coerce.number().positive(),
  monthly_expenses: z.coerce.number().min(0),
  existing_monthly_emi: z.coerce.number().min(0),
  employment_duration_months: z.coerce.number().int().min(0),
  credit_score: z.coerce.number().int().min(300).max(900),
  requested_amount: z.coerce.number().positive(),
  requested_tenure_months: z.coerce.number().int().positive(),
  interest_rate: z.coerce.number().min(0).max(60),
  purpose: z.string().min(3, "Describe the loan purpose"),
});

type ApplyValues = z.infer<typeof applySchema>;

export default function ApplyLoanPage() {
  const { user } = useAuth();
  const router = useRouter();
  const [products, setProducts] = useState<LoanProduct[]>([]);
  const [submitting, setSubmitting] = useState(false);

  const prof = user?.customer_profile;

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    formState: { errors },
  } = useForm<ApplyValues>({
    resolver: zodResolver(applySchema),
    defaultValues: {
      applicant_name: user?.full_name || "",
      applicant_email: user?.email || "",
      applicant_phone: user?.phone || "+1-555-0100",
      age: prof?.age || 30,
      employment_type: (prof?.employment_type as ApplyValues["employment_type"]) || "salaried",
      residential_status: (prof?.residential_status as ApplyValues["residential_status"]) || "rented",
      monthly_income: Number(prof?.monthly_income || 6500),
      monthly_expenses: Number(prof?.monthly_expenses || 2200),
      existing_monthly_emi: Number(prof?.existing_monthly_emi || 300),
      employment_duration_months: prof?.employment_duration_months || 36,
      credit_score: prof?.credit_score || 720,
      requested_amount: 15000,
      requested_tenure_months: 36,
      interest_rate: 9.5,
      purpose: "",
    },
  });

  useEffect(() => {
    if (!user) return;
    const p = user.customer_profile;
    setValue("applicant_name", user.full_name || "");
    setValue("applicant_email", user.email || "");
    setValue("applicant_phone", user.phone || "+1-555-0100");
    if (p) {
      setValue("age", p.age);
      setValue("employment_type", p.employment_type as ApplyValues["employment_type"]);
      setValue("residential_status", p.residential_status as ApplyValues["residential_status"]);
      setValue("monthly_income", Number(p.monthly_income));
      setValue("monthly_expenses", Number(p.monthly_expenses));
      setValue("existing_monthly_emi", Number(p.existing_monthly_emi));
      setValue("employment_duration_months", p.employment_duration_months);
      setValue("credit_score", p.credit_score);
    }
  }, [user, setValue]);

  useEffect(() => {
    api
      .get<LoanProduct[]>("/loan-products?active_only=true")
      .then((list) => {
        setProducts(list);
        if (list.length > 0) {
          const p = list[0];
          setValue("loan_product_id", p.id);
          setValue("requested_amount", Math.max(Number(p.min_amount), Math.min(15000, Number(p.max_amount))));
          setValue("requested_tenure_months", Math.max(p.min_tenure_months, Math.min(36, p.max_tenure_months)));
          setValue("interest_rate", Number(p.min_interest_rate));
        }
      })
      .catch(() => {});
  }, [setValue]);

  const selectedProductId = Number(watch("loan_product_id"));
  const selectedProduct = products.find((p) => p.id === selectedProductId);
  const reqAmt = Number(watch("requested_amount") || 0);
  const reqTenure = Number(watch("requested_tenure_months") || 1);
  const rate = Number(watch("interest_rate") || 0);

  const monthlyRate = rate / 1200;
  const estEmi =
    reqAmt > 0 && reqTenure > 0
      ? monthlyRate === 0
        ? reqAmt / reqTenure
        : (reqAmt * monthlyRate * Math.pow(1 + monthlyRate, reqTenure)) /
          (Math.pow(1 + monthlyRate, reqTenure) - 1)
      : 0;

  const onProductChange = (prodId: number) => {
    setValue("loan_product_id", prodId);
    const prod = products.find((p) => p.id === prodId);
    if (!prod) return;
    setValue("requested_amount", Number(prod.min_amount));
    setValue("requested_tenure_months", prod.min_tenure_months);
    setValue("interest_rate", Number(prod.min_interest_rate));
  };

  const onSubmit = async (values: ApplyValues) => {
    setSubmitting(true);
    try {
      const created = await api.post<LoanApplication>("/applications", values);
      toast.success(`Application ${created.application_number} submitted!`);
      router.push(`/applications/${created.id}`);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to submit application");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AppShell
      allowedRoles={["customer"]}
      title="Apply for a Loan"
      subtitle="Select a loan product, enter synthetic borrower details, and receive an instant AI risk indicator"
    >
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-8">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <FilePlus2 className="h-4 w-4 text-[#2563EB]" /> Loan Application Form
            </CardTitle>
            <CardDescription>All fields validated against active product bounds</CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              <div className="space-y-1">
                <Label>Loan Product</Label>
                <SelectInput
                  value={selectedProductId || ""}
                  onChange={(e) => onProductChange(Number(e.target.value))}
                >
                  {products.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name} ({p.loan_type.toUpperCase()})
                    </option>
                  ))}
                </SelectInput>
                {selectedProduct && (
                  <p className="text-[11px] text-muted-foreground">
                    Allowed: {formatCurrency(selectedProduct.min_amount)}–
                    {formatCurrency(selectedProduct.max_amount)} •{" "}
                    {selectedProduct.min_interest_rate}%–{selectedProduct.max_interest_rate}% •{" "}
                    {selectedProduct.min_tenure_months}–{selectedProduct.max_tenure_months} months
                  </p>
                )}
              </div>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                <div className="space-y-1">
                  <Label>Applicant Name</Label>
                  <Input {...register("applicant_name")} />
                </div>
                <div className="space-y-1">
                  <Label>Email</Label>
                  <Input type="email" {...register("applicant_email")} />
                </div>
                <div className="space-y-1">
                  <Label>Phone</Label>
                  <Input {...register("applicant_phone")} />
                </div>
              </div>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                <div className="space-y-1">
                  <Label>Age</Label>
                  <Input type="number" {...register("age")} />
                </div>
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
                  <Label>Residential Status</Label>
                  <SelectInput {...register("residential_status")}>
                    <option value="rented">Rented</option>
                    <option value="owned">Owned</option>
                    <option value="mortgaged">Mortgaged</option>
                    <option value="living_with_family">Living with Family</option>
                  </SelectInput>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                <div className="space-y-1">
                  <Label>Monthly Income ($)</Label>
                  <Input type="number" step="100" {...register("monthly_income")} />
                </div>
                <div className="space-y-1">
                  <Label>Monthly Expenses ($)</Label>
                  <Input type="number" step="50" {...register("monthly_expenses")} />
                </div>
                <div className="space-y-1">
                  <Label>Existing EMI ($)</Label>
                  <Input type="number" step="50" {...register("existing_monthly_emi")} />
                </div>
                <div className="space-y-1">
                  <Label>Credit Score</Label>
                  <Input type="number" min={300} max={900} {...register("credit_score")} />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                <div className="space-y-1">
                  <Label>Employment Duration (mo)</Label>
                  <Input type="number" {...register("employment_duration_months")} />
                </div>
                <div className="space-y-1">
                  <Label>Requested Amount ($)</Label>
                  <Input type="number" step="500" {...register("requested_amount")} />
                </div>
                <div className="space-y-1">
                  <Label>Tenure (months)</Label>
                  <Input type="number" {...register("requested_tenure_months")} />
                </div>
                <div className="space-y-1">
                  <Label>Interest Rate (%)</Label>
                  <Input type="number" step="0.25" {...register("interest_rate")} />
                </div>
              </div>

              <div className="space-y-1">
                <Label>Loan Purpose</Label>
                <Textarea placeholder="Explain the intended use of funds..." {...register("purpose")} />
                {errors.purpose && <p className="text-xs text-[#DC2626]">{errors.purpose.message}</p>}
              </div>

              <Button type="submit" variant="secondary" size="lg" disabled={submitting}>
                {submitting ? "Submitting & Running Risk Engine..." : "Submit Loan Application"}
              </Button>
            </form>
          </CardContent>
        </Card>

        <div className="space-y-4 lg:col-span-4">
          <Card>
            <CardHeader>
              <CardTitle>Estimated Monthly EMI</CardTitle>
              <CardDescription>Live installment preview before submission</CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              <p className="font-mono text-3xl font-bold text-[#2563EB]">{formatCurrency(estEmi)}</p>
              <p className="text-xs text-muted-foreground">
                Total estimated repayment: {formatCurrency(estEmi * reqTenure)} over {reqTenure} months.
              </p>
            </CardContent>
          </Card>

          <AlertBanner
            variant="info"
            title="Human-in-the-Loop Underwriting"
            description="Submitting triggers an automatic synthetic AI risk score for officer decision-support. Final approval or rejection is always reviewed manually."
          />
        </div>
      </div>
    </AppShell>
  );
}
