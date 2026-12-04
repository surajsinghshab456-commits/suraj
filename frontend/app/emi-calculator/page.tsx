"use client";

import React from "react";
import Link from "next/link";
import { ArrowLeft, ShieldCheck } from "lucide-react";
import { EMICalculatorView } from "@/components/features/EMICalculatorView";
import { Button } from "@/components/ui/primitives";

export default function PublicEMICalculatorPage() {
  return (
    <div className="min-h-screen bg-background">
      <header className="border-b border-border bg-card">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6">
          <Link href="/" className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#2563EB] text-white">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <span className="text-base font-bold">LoanWise AI</span>
          </Link>
          <div className="flex items-center gap-2">
            <Link href="/">
              <Button variant="ghost" size="sm">
                <ArrowLeft className="h-3.5 w-3.5" /> Home
              </Button>
            </Link>
            <Link href="/login">
              <Button variant="secondary" size="sm">Sign In</Button>
            </Link>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-7xl p-4 md:p-6">
        <div className="mb-6">
          <h1 className="text-2xl font-bold tracking-tight">Interactive EMI Calculator</h1>
          <p className="text-sm text-muted-foreground">
            Compute monthly installments, interest breakdown, and full amortization schedules.
          </p>
        </div>
        <EMICalculatorView />
      </main>
    </div>
  );
}
