"use client";

import React, { useEffect, useState } from "react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Calculator, Download } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/services/api";
import { formatCurrency, formatDate } from "@/lib/utils";
import type { EMICalculationResponse, LoanProduct } from "@/types";
import {
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  Input,
  Label,
  SelectInput,
} from "@/components/ui/primitives";

export function EMICalculatorView() {
  const [products, setProducts] = useState<LoanProduct[]>([]);
  const [selectedProductId, setSelectedProductId] = useState<string>("");
  const [principal, setPrincipal] = useState<number>(25000);
  const [annualRate, setAnnualRate] = useState<number>(9.5);
  const [tenureValue, setTenureValue] = useState<number>(36);
  const [tenureUnit, setTenureUnit] = useState<"months" | "years">("months");
  const [result, setResult] = useState<EMICalculationResponse | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api
      .get<LoanProduct[]>("/loan-products?active_only=true", false)
      .then(setProducts)
      .catch(() => {});
  }, []);

  const tenureMonths = tenureUnit === "years" ? tenureValue * 12 : tenureValue;

  const calculate = async () => {
    if (principal <= 0 || annualRate < 0 || tenureMonths <= 0) {
      toast.error("Please enter valid positive principal, non-negative rate, and positive tenure.");
      return;
    }
    setLoading(true);
    try {
      const data = await api.post<EMICalculationResponse>(
        "/emi/calculate",
        {
          principal,
          annual_interest_rate: annualRate,
          tenure_months: tenureMonths,
        },
        false
      );
      setResult(data);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to calculate EMI");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    calculate();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const applyProductPreset = (productId: string) => {
    setSelectedProductId(productId);
    const prod = products.find((p) => String(p.id) === productId);
    if (!prod) return;
    const midAmt = Math.round((Number(prod.min_amount) + Number(prod.max_amount)) / 2 / 500) * 500;
    const midRate = Number(((Number(prod.min_interest_rate) + Number(prod.max_interest_rate)) / 2).toFixed(2));
    const midTenure = Math.round((prod.min_tenure_months + prod.max_tenure_months) / 2);
    setPrincipal(midAmt);
    setAnnualRate(midRate);
    setTenureUnit("months");
    setTenureValue(midTenure);
  };

  const downloadScheduleCsv = () => {
    if (!result) return;
    const header = "Installment,Payment Date,Opening Balance,EMI,Principal,Interest,Closing Balance\n";
    const lines = result.schedule
      .map(
        (r) =>
          `${r.installment_number},${r.payment_date},${r.opening_balance},${r.emi_amount},${r.principal_component},${r.interest_component},${r.closing_balance}`
      )
      .join("\n");
    const blob = new Blob([header + lines], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "loanwise_amortization_schedule.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  const pieData = result
    ? [
        { name: "Principal", value: Number(result.principal), color: "#2563EB" },
        { name: "Total Interest", value: Number(result.total_interest), color: "#F59E0B" },
      ]
    : [];

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Controls */}
        <Card className="lg:col-span-5">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Calculator className="h-4 w-4 text-[#2563EB]" /> Loan Parameters
            </CardTitle>
            <CardDescription>
              EMI = P × R × (1 + R)^N / ((1 + R)^N - 1). Supports 0% interest simulations.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {products.length > 0 && (
              <div className="space-y-1.5">
                <Label>Load Product Preset (Optional)</Label>
                <SelectInput
                  value={selectedProductId}
                  onChange={(e) => applyProductPreset(e.target.value)}
                >
                  <option value="">Custom Loan Parameters</option>
                  {products.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name} ({p.min_interest_rate}%–{p.max_interest_rate}%)
                    </option>
                  ))}
                </SelectInput>
              </div>
            )}

            <div className="space-y-1.5">
              <div className="flex items-center justify-between">
                <Label>Principal Loan Amount ($)</Label>
                <span className="font-mono text-xs font-semibold text-[#2563EB]">
                  {formatCurrency(principal)}
                </span>
              </div>
              <Input
                type="number"
                min={100}
                step={500}
                value={principal}
                onChange={(e) => setPrincipal(Number(e.target.value))}
              />
              <input
                type="range"
                min={1000}
                max={500000}
                step={500}
                value={Math.min(principal, 500000)}
                onChange={(e) => setPrincipal(Number(e.target.value))}
                className="w-full accent-[#2563EB]"
              />
            </div>

            <div className="space-y-1.5">
              <div className="flex items-center justify-between">
                <Label>Annual Interest Rate (% p.a.)</Label>
                <span className="font-mono text-xs font-semibold text-[#2563EB]">
                  {annualRate}%
                </span>
              </div>
              <Input
                type="number"
                min={0}
                max={60}
                step={0.25}
                value={annualRate}
                onChange={(e) => setAnnualRate(Number(e.target.value))}
              />
              <input
                type="range"
                min={0}
                max={30}
                step={0.25}
                value={Math.min(annualRate, 30)}
                onChange={(e) => setAnnualRate(Number(e.target.value))}
                className="w-full accent-[#2563EB]"
              />
            </div>

            <div className="grid grid-cols-3 gap-3">
              <div className="col-span-2 space-y-1.5">
                <Label>Loan Tenure</Label>
                <Input
                  type="number"
                  min={1}
                  max={tenureUnit === "years" ? 40 : 480}
                  value={tenureValue}
                  onChange={(e) => setTenureValue(Number(e.target.value))}
                />
              </div>
              <div className="space-y-1.5">
                <Label>Unit</Label>
                <SelectInput
                  value={tenureUnit}
                  onChange={(e) => {
                    const next = e.target.value as "months" | "years";
                    if (next === "years" && tenureUnit === "months") {
                      setTenureValue(Math.max(1, Math.round(tenureValue / 12)));
                    } else if (next === "months" && tenureUnit === "years") {
                      setTenureValue(tenureValue * 12);
                    }
                    setTenureUnit(next);
                  }}
                >
                  <option value="months">Months</option>
                  <option value="years">Years</option>
                </SelectInput>
              </div>
            </div>

            <Button className="w-full" variant="secondary" onClick={calculate} disabled={loading}>
              {loading ? "Calculating..." : "Calculate EMI & Schedule"}
            </Button>
          </CardContent>
        </Card>

        {/* Summary & Breakdown */}
        <div className="space-y-4 lg:col-span-7">
          {result && (
            <>
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                <Card className="border-blue-200 bg-blue-50/50 dark:border-blue-900 dark:bg-blue-950/20">
                  <CardContent className="p-5">
                    <p className="text-xs font-medium text-muted-foreground">Monthly EMI</p>
                    <p className="mt-1 font-mono text-2xl font-bold text-[#2563EB]">
                      {formatCurrency(result.monthly_emi)}
                    </p>
                    <p className="mt-1 text-[11px] text-muted-foreground">
                      For {result.tenure_months} monthly installments
                    </p>
                  </CardContent>
                </Card>

                <Card>
                  <CardContent className="p-5">
                    <p className="text-xs font-medium text-muted-foreground">Total Interest Payable</p>
                    <p className="mt-1 font-mono text-2xl font-bold text-amber-600">
                      {formatCurrency(result.total_interest)}
                    </p>
                    <p className="mt-1 text-[11px] text-muted-foreground">
                      {result.interest_percentage}% of total payment
                    </p>
                  </CardContent>
                </Card>

                <Card>
                  <CardContent className="p-5">
                    <p className="text-xs font-medium text-muted-foreground">Total Repayment</p>
                    <p className="mt-1 font-mono text-2xl font-bold">
                      {formatCurrency(result.total_repayment)}
                    </p>
                    <p className="mt-1 text-[11px] text-muted-foreground">
                      Principal {result.principal_percentage}% + Interest
                    </p>
                  </CardContent>
                </Card>
              </div>

              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                <Card>
                  <CardHeader>
                    <CardTitle className="text-sm">Principal vs Interest Split</CardTitle>
                  </CardHeader>
                  <CardContent className="h-56">
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={pieData}
                          dataKey="value"
                          nameKey="name"
                          cx="50%"
                          cy="50%"
                          innerRadius={48}
                          outerRadius={76}
                          paddingAngle={3}
                        >
                          {pieData.map((entry, idx) => (
                            <Cell key={idx} fill={entry.color} />
                          ))}
                        </Pie>
                        <Tooltip formatter={(v: number) => formatCurrency(v)} />
                      </PieChart>
                    </ResponsiveContainer>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader>
                    <CardTitle className="text-sm">Remaining Balance Curve</CardTitle>
                  </CardHeader>
                  <CardContent className="h-56">
                    <ResponsiveContainer width="100%" height="100%">
                      <AreaChart
                        data={result.schedule.map((row) => ({
                          installment_number: row.installment_number,
                          closing_balance: Number(row.closing_balance),
                        }))}
                      >
                        <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                        <XAxis dataKey="installment_number" tick={{ fontSize: 11 }} />
                        <YAxis tick={{ fontSize: 11 }} tickFormatter={(v) => `$${Math.round(v / 1000)}k`} />
                        <Tooltip formatter={(v: number) => formatCurrency(v)} />
                        <Area
                          type="monotone"
                          dataKey="closing_balance"
                          name="Closing Balance"
                          stroke="#2563EB"
                          fill="#2563EB"
                          fillOpacity={0.18}
                        />
                      </AreaChart>
                    </ResponsiveContainer>
                  </CardContent>
                </Card>
              </div>
            </>
          )}
        </div>
      </div>

      {/* Amortization Schedule */}
      {result && (
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>Amortization Schedule</CardTitle>
              <CardDescription>
                Installment-by-installment breakdown ({result.schedule.length} months)
              </CardDescription>
            </div>
            <Button variant="outline" size="sm" onClick={downloadScheduleCsv}>
              <Download className="h-3.5 w-3.5" /> Export CSV
            </Button>
          </CardHeader>
          <CardContent>
            <div className="max-h-96 overflow-auto rounded-xl border border-border">
              <table className="w-full text-left text-xs">
                <thead className="sticky top-0 bg-muted/95 text-muted-foreground backdrop-blur">
                  <tr>
                    <th className="px-4 py-2.5 font-semibold">#</th>
                    <th className="px-4 py-2.5 font-semibold">Payment Date</th>
                    <th className="px-4 py-2.5 font-semibold">Opening Balance</th>
                    <th className="px-4 py-2.5 font-semibold">EMI Amount</th>
                    <th className="px-4 py-2.5 font-semibold">Principal</th>
                    <th className="px-4 py-2.5 font-semibold">Interest</th>
                    <th className="px-4 py-2.5 font-semibold">Closing Balance</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border font-mono">
                  {result.schedule.map((row) => (
                    <tr key={row.installment_number} className="hover:bg-muted/40">
                      <td className="px-4 py-2">{row.installment_number}</td>
                      <td className="px-4 py-2 font-sans">{formatDate(row.payment_date)}</td>
                      <td className="px-4 py-2">{formatCurrency(row.opening_balance)}</td>
                      <td className="px-4 py-2 font-semibold">{formatCurrency(row.emi_amount)}</td>
                      <td className="px-4 py-2 text-emerald-600">{formatCurrency(row.principal_component)}</td>
                      <td className="px-4 py-2 text-amber-600">{formatCurrency(row.interest_component)}</td>
                      <td className="px-4 py-2">{formatCurrency(row.closing_balance)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
