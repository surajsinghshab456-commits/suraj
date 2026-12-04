"use client";

import React, { useEffect, useState } from "react";
import { Briefcase, Plus, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { AppShell } from "@/components/AppShell";
import { api } from "@/services/api";
import { formatCurrency, formatLabel } from "@/lib/utils";
import type { LoanProduct, LoanType } from "@/types";
import {
  Badge,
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

export default function AdminProductsPage() {
  const [products, setProducts] = useState<LoanProduct[]>([]);
  const [name, setName] = useState("");
  const [loanType, setLoanType] = useState<LoanType>("personal");
  const [minAmount, setMinAmount] = useState(2000);
  const [maxAmount, setMaxAmount] = useState(50000);
  const [minRate, setMinRate] = useState(8);
  const [maxRate, setMaxRate] = useState(16);
  const [minTenure, setMinTenure] = useState(12);
  const [maxTenure, setMaxTenure] = useState(60);
  const [description, setDescription] = useState("");
  const [saving, setSaving] = useState(false);

  const load = async () => {
    const data = await api.get<LoanProduct[]>("/loan-products");
    setProducts(data);
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.post("/loan-products", {
        name,
        loan_type: loanType,
        min_amount: minAmount,
        max_amount: maxAmount,
        min_interest_rate: minRate,
        max_interest_rate: maxRate,
        min_tenure_months: minTenure,
        max_tenure_months: maxTenure,
        description,
        is_active: true,
      });
      toast.success("Loan product created");
      setName("");
      setDescription("");
      await load();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to create product");
    } finally {
      setSaving(false);
    }
  };

  const toggleActive = async (prod: LoanProduct) => {
    try {
      await api.put(`/loan-products/${prod.id}`, { is_active: !prod.is_active });
      toast.success(`Product ${!prod.is_active ? "activated" : "deactivated"}`);
      await load();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to update product");
    }
  };

  const handleDelete = async (id: number) => {
    try {
      const res = await api.delete<{ message: string }>(`/loan-products/${id}`);
      toast.success(res.message);
      await load();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to remove product");
    }
  };

  return (
    <AppShell
      allowedRoles={["admin"]}
      title="Loan Product Management"
      subtitle="Configure interest rate bands, amount limits, and tenures across all 5 loan categories"
    >
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-5">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Plus className="h-4 w-4 text-[#2563EB]" /> New Loan Product
            </CardTitle>
            <CardDescription>Products automatically populate the application &amp; EMI presets.</CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleCreate} className="space-y-3">
              <div className="space-y-1">
                <Label>Product Name</Label>
                <Input
                  required
                  placeholder="e.g., GreenDrive EV Finance"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                />
              </div>
              <div className="space-y-1">
                <Label>Loan Category</Label>
                <SelectInput
                  value={loanType}
                  onChange={(e) => setLoanType(e.target.value as LoanType)}
                >
                  <option value="personal">Personal Loan</option>
                  <option value="home">Home Loan</option>
                  <option value="education">Education Loan</option>
                  <option value="business">Business Loan</option>
                  <option value="vehicle">Vehicle Loan</option>
                </SelectInput>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-1">
                  <Label>Min Amount ($)</Label>
                  <Input type="number" value={minAmount} onChange={(e) => setMinAmount(Number(e.target.value))} />
                </div>
                <div className="space-y-1">
                  <Label>Max Amount ($)</Label>
                  <Input type="number" value={maxAmount} onChange={(e) => setMaxAmount(Number(e.target.value))} />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-1">
                  <Label>Min Rate (%)</Label>
                  <Input type="number" step="0.25" value={minRate} onChange={(e) => setMinRate(Number(e.target.value))} />
                </div>
                <div className="space-y-1">
                  <Label>Max Rate (%)</Label>
                  <Input type="number" step="0.25" value={maxRate} onChange={(e) => setMaxRate(Number(e.target.value))} />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-1">
                  <Label>Min Tenure (mo)</Label>
                  <Input type="number" value={minTenure} onChange={(e) => setMinTenure(Number(e.target.value))} />
                </div>
                <div className="space-y-1">
                  <Label>Max Tenure (mo)</Label>
                  <Input type="number" value={maxTenure} onChange={(e) => setMaxTenure(Number(e.target.value))} />
                </div>
              </div>
              <div className="space-y-1">
                <Label>Description</Label>
                <Textarea
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Product terms and target borrowers..."
                />
              </div>
              <Button type="submit" variant="secondary" className="w-full" disabled={saving}>
                {saving ? "Creating..." : "Create Loan Product"}
              </Button>
            </form>
          </CardContent>
        </Card>

        <div className="space-y-4 lg:col-span-7">
          {products.map((prod) => (
            <Card key={prod.id}>
              <CardContent className="flex flex-col justify-between gap-4 p-5 sm:flex-row sm:items-center">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <Briefcase className="h-4 w-4 text-[#2563EB]" />
                    <h4 className="font-semibold">{prod.name}</h4>
                    <Badge variant={prod.is_active ? "success" : "neutral"}>
                      {prod.is_active ? "Active" : "Inactive"}
                    </Badge>
                    <Badge variant="info">{formatLabel(prod.loan_type)}</Badge>
                  </div>
                  <p className="text-xs text-muted-foreground">{prod.description}</p>
                  <p className="font-mono text-xs text-foreground/80">
                    {formatCurrency(prod.min_amount)} – {formatCurrency(prod.max_amount)} •{" "}
                    {prod.min_interest_rate}%–{prod.max_interest_rate}% •{" "}
                    {prod.min_tenure_months}–{prod.max_tenure_months} mo
                  </p>
                </div>
                <div className="flex shrink-0 items-center gap-2">
                  <Button size="sm" variant="outline" onClick={() => toggleActive(prod)}>
                    {prod.is_active ? "Disable" : "Enable"}
                  </Button>
                  <Button size="sm" variant="ghost" onClick={() => handleDelete(prod.id)}>
                    <Trash2 className="h-4 w-4 text-[#DC2626]" />
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    </AppShell>
  );
}
