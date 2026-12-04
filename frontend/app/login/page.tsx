"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { ShieldCheck, ArrowRight } from "lucide-react";
import { toast } from "sonner";
import { getHomePathForRole, useAuth } from "@/hooks/useAuth";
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
} from "@/components/ui/primitives";

const loginSchema = z.object({
  email: z.string().email("Enter a valid email address"),
  password: z.string().min(1, "Password is required"),
});

type LoginFormValues = z.infer<typeof loginSchema>;

export default function LoginPage() {
  const { login } = useAuth();
  const router = useRouter();
  const [submitting, setSubmitting] = useState(false);

  const {
    register,
    handleSubmit,
    setValue,
    formState: { errors },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
  });

  const onSubmit = async (values: LoginFormValues) => {
    setSubmitting(true);
    try {
      const user = await login(values.email, values.password);
      toast.success(`Welcome back, ${user.full_name}`);
      router.push(getHomePathForRole(user.role));
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Invalid credentials");
    } finally {
      setSubmitting(false);
    }
  };

  const fillDemo = (email: string, password: string) => {
    setValue("email", email);
    setValue("password", password);
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-[#F8FAFC] p-4 dark:bg-background">
      <div className="w-full max-w-md space-y-5">
        <div className="text-center">
          <Link href="/" className="inline-flex items-center gap-2.5">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#2563EB] text-white shadow">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <span className="text-xl font-bold tracking-tight">LoanWise AI</span>
          </Link>
          <p className="mt-1 text-xs text-muted-foreground">
            Intelligent Loan Management &amp; Credit Risk Platform
          </p>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Sign in to your account</CardTitle>
            <CardDescription>Access your role-based FinTech workspace</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              <div className="space-y-1.5">
                <Label htmlFor="email">Email Address</Label>
                <Input id="email" type="email" placeholder="name@loanwise.ai" {...register("email")} />
                {errors.email && <p className="text-xs text-[#DC2626]">{errors.email.message}</p>}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="password">Password</Label>
                <Input id="password" type="password" placeholder="••••••••" {...register("password")} />
                {errors.password && <p className="text-xs text-[#DC2626]">{errors.password.message}</p>}
              </div>

              <Button type="submit" variant="secondary" className="w-full" disabled={submitting}>
                {submitting ? "Signing in..." : "Sign In"} <ArrowRight className="h-4 w-4" />
              </Button>
            </form>

            <div className="border-t border-border pt-4">
              <p className="mb-2 text-xs font-semibold text-muted-foreground">
                Quick Demo Accounts (Synthetic Data):
              </p>
              <div className="grid grid-cols-3 gap-2">
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => fillDemo("admin@loanwise.ai", "Admin@1234")}
                >
                  Admin
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => fillDemo("officer1@loanwise.ai", "Officer@1234")}
                >
                  Officer
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => fillDemo("customer1@loanwise.ai", "Customer@1234")}
                >
                  Customer
                </Button>
              </div>
            </div>

            <p className="text-center text-xs text-muted-foreground">
              New borrower?{" "}
              <Link href="/register" className="font-semibold text-[#2563EB] hover:underline">
                Create an account
              </Link>
            </p>
          </CardContent>
        </Card>

        <AlertBanner
          variant="info"
          title="Educational Demo Disclaimer"
          description="All profiles, scores, and disbursements are synthetic for FinTech learning and demonstration."
        />
      </div>
    </div>
  );
}
