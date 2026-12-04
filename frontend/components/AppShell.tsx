"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  Activity,
  BarChart3,
  Bell,
  Briefcase,
  Calculator,
  CheckCheck,
  CreditCard,
  FileBarChart2,
  FileCheck2,
  FilePlus2,
  FolderKanban,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  Settings,
  ShieldAlert,
  ShieldCheck,
  Sun,
  UserCog,
  Users,
  Wallet,
  X,
} from "lucide-react";
import { useAuth, getHomePathForRole } from "@/hooks/useAuth";
import { api } from "@/services/api";
import { cn, formatDate } from "@/lib/utils";
import type { NotificationItem, UserRole } from "@/types";
import { Badge, Button, Skeleton } from "@/components/ui/primitives";

interface NavItem {
  label: string;
  href: string;
  icon: React.ComponentType<{ className?: string }>;
}

const NAV_BY_ROLE: Record<UserRole, NavItem[]> = {
  admin: [
    { label: "Admin Dashboard", href: "/admin/dashboard", icon: LayoutDashboard },
    { label: "All Applications", href: "/admin/applications", icon: FolderKanban },
    { label: "Customer Directory", href: "/admin/customers", icon: Users },
    { label: "Loan Products", href: "/admin/products", icon: Briefcase },
    { label: "Credit Risk Analytics", href: "/admin/risk-analytics", icon: ShieldAlert },
    { label: "Repayment Management", href: "/admin/repayments", icon: CreditCard },
    { label: "Reports & Exports", href: "/admin/reports", icon: FileBarChart2 },
    { label: "User & Audit Logs", href: "/admin/users", icon: UserCog },
    { label: "EMI Calculator", href: "/customer/emi-calculator", icon: Calculator },
    { label: "Eligibility Analyzer", href: "/eligibility", icon: Activity },
    { label: "Settings", href: "/admin/settings", icon: Settings },
  ],
  loan_officer: [
    { label: "Officer Dashboard", href: "/officer/dashboard", icon: LayoutDashboard },
    { label: "Assigned Applications", href: "/officer/applications", icon: FolderKanban },
    { label: "Application Review", href: "/officer/review", icon: FileCheck2 },
    { label: "Risk Assessment", href: "/officer/risk-assessment", icon: ShieldAlert },
    { label: "Customer Directory", href: "/admin/customers", icon: Users },
    { label: "Eligibility Analyzer", href: "/eligibility", icon: Activity },
    { label: "EMI Calculator", href: "/customer/emi-calculator", icon: Calculator },
    { label: "Reports", href: "/admin/reports", icon: FileBarChart2 },
  ],
  customer: [
    { label: "Customer Dashboard", href: "/customer/dashboard", icon: LayoutDashboard },
    { label: "Apply for Loan", href: "/customer/apply", icon: FilePlus2 },
    { label: "My Applications", href: "/customer/applications", icon: FolderKanban },
    { label: "My Loans & Schedules", href: "/customer/loans", icon: Wallet },
    { label: "Repayment History", href: "/customer/repayments", icon: CreditCard },
    { label: "EMI Calculator", href: "/customer/emi-calculator", icon: Calculator },
    { label: "Eligibility Analyzer", href: "/eligibility", icon: Activity },
    { label: "My Profile", href: "/customer/profile", icon: Settings },
  ],
};

export function AppShell({
  children,
  allowedRoles,
  title,
  subtitle,
}: {
  children: React.ReactNode;
  allowedRoles?: UserRole[];
  title?: string;
  subtitle?: string;
}) {
  const { user, loading, logout, theme, toggleTheme } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);

  useEffect(() => {
    if (!loading && !user) {
      router.replace("/login");
    } else if (!loading && user && allowedRoles && !allowedRoles.includes(user.role)) {
      router.replace(getHomePathForRole(user.role));
    }
  }, [loading, user, allowedRoles, router]);

  useEffect(() => {
    if (!user) return;
    api
      .get<NotificationItem[]>("/notifications")
      .then(setNotifications)
      .catch(() => {});
  }, [user, pathname]);

  const markRead = async (id: number) => {
    try {
      await api.patch(`/notifications/${id}/read`);
      setNotifications((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
    } catch {
      // ignore
    }
  };

  const markAllRead = async () => {
    try {
      await api.post("/notifications/read-all");
      setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
    } catch {
      // ignore
    }
  };

  if (loading || !user) {
    return (
      <div className="min-h-screen bg-background p-6">
        <div className="mx-auto max-w-6xl space-y-4">
          <Skeleton className="h-14 w-full" />
          <div className="grid grid-cols-1 gap-4 md:grid-cols-4">
            <Skeleton className="h-28" />
            <Skeleton className="h-28" />
            <Skeleton className="h-28" />
            <Skeleton className="h-28" />
          </div>
          <Skeleton className="h-80 w-full" />
        </div>
      </div>
    );
  }

  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return null;
  }

  const navItems = NAV_BY_ROLE[user.role] || [];
  const unreadCount = notifications.filter((n) => !n.is_read).length;

  return (
    <div className="flex min-h-screen bg-background text-foreground">
      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/50 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={cn(
          "fixed inset-y-0 left-0 z-50 flex w-64 flex-col border-r border-border bg-[#111827] text-slate-100 transition-transform duration-200 lg:static lg:translate-x-0",
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        )}
      >
        <div className="flex h-16 items-center justify-between border-b border-slate-800 px-5">
          <Link href={getHomePathForRole(user.role)} className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#2563EB] text-white shadow">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <div>
              <span className="block text-sm font-bold tracking-tight text-white">LoanWise AI</span>
              <span className="block text-[10px] font-medium uppercase tracking-wider text-blue-300">
                Credit Intelligence
              </span>
            </div>
          </Link>
          <button
            className="rounded-lg p-1 text-slate-400 hover:text-white lg:hidden"
            onClick={() => setSidebarOpen(false)}
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
          {navItems.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setSidebarOpen(false)}
                className={cn(
                  "flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors",
                  active
                    ? "bg-[#2563EB] text-white shadow-sm"
                    : "text-slate-300 hover:bg-slate-800/80 hover:text-white"
                )}
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>

        <div className="border-t border-slate-800 p-4">
          <div className="rounded-xl bg-slate-800/70 p-3">
            <p className="text-xs font-semibold text-white truncate">{user.full_name}</p>
            <p className="text-[11px] text-slate-400 truncate">{user.email}</p>
            <div className="mt-2 flex items-center justify-between">
              <span className="inline-flex items-center rounded-full bg-blue-500/20 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-blue-300">
                {user.role.replace("_", " ")}
              </span>
              <button
                onClick={logout}
                className="inline-flex items-center gap-1 text-xs text-slate-300 hover:text-red-300"
                title="Sign out"
              >
                <LogOut className="h-3.5 w-3.5" />
                Logout
              </button>
            </div>
          </div>
          <p className="mt-2.5 text-[10px] leading-snug text-slate-400">
            Educational simulation using synthetic data. Not real banking advice.
          </p>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Top Navbar */}
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-border bg-card/90 px-4 backdrop-blur md:px-6">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="rounded-xl border border-border p-2 text-foreground hover:bg-muted lg:hidden"
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div>
              {title && <h1 className="text-base font-semibold tracking-tight md:text-lg">{title}</h1>}
              {subtitle && <p className="hidden text-xs text-muted-foreground sm:block">{subtitle}</p>}
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            <Badge variant="info" className="hidden sm:inline-flex">
              <BarChart3 className="mr-1 h-3 w-3" /> Synthetic Demo Mode
            </Badge>

            <button
              onClick={toggleTheme}
              className="flex h-9 w-9 items-center justify-center rounded-xl border border-border bg-background text-foreground hover:bg-muted"
              title="Toggle theme"
              aria-label="Toggle theme"
            >
              {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>

            <div className="relative">
              <button
                onClick={() => setNotifOpen((v) => !v)}
                className="relative flex h-9 w-9 items-center justify-center rounded-xl border border-border bg-background text-foreground hover:bg-muted"
                aria-label="Notifications"
              >
                <Bell className="h-4 w-4" />
                {unreadCount > 0 && (
                  <span className="absolute -right-1 -top-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-[#DC2626] px-1 text-[10px] font-bold text-white">
                    {unreadCount}
                  </span>
                )}
              </button>

              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 rounded-2xl border border-border bg-card p-3 shadow-xl sm:w-96 z-50">
                  <div className="flex items-center justify-between border-b border-border pb-2">
                    <span className="text-sm font-semibold">Notifications</span>
                    {unreadCount > 0 && (
                      <button
                        onClick={markAllRead}
                        className="inline-flex items-center gap-1 text-xs font-medium text-[#2563EB] hover:underline"
                      >
                        <CheckCheck className="h-3.5 w-3.5" /> Mark all read
                      </button>
                    )}
                  </div>
                  <div className="mt-2 max-h-80 space-y-2 overflow-y-auto">
                    {notifications.length === 0 ? (
                      <p className="py-6 text-center text-xs text-muted-foreground">No notifications yet.</p>
                    ) : (
                      notifications.map((n) => (
                        <div
                          key={n.id}
                          onClick={() => {
                            if (!n.is_read) markRead(n.id);
                            if (n.link_url) {
                              setNotifOpen(false);
                              router.push(n.link_url);
                            }
                          }}
                          className={cn(
                            "cursor-pointer rounded-xl border p-2.5 text-xs transition-colors",
                            n.is_read
                              ? "border-border bg-background/60 opacity-80"
                              : "border-blue-200 bg-blue-50/70 dark:border-blue-900 dark:bg-blue-950/30"
                          )}
                        >
                          <div className="flex items-start justify-between gap-2">
                            <p className="font-semibold">{n.title}</p>
                            {!n.is_read && <span className="mt-1 h-2 w-2 shrink-0 rounded-full bg-[#2563EB]" />}
                          </div>
                          <p className="mt-1 text-muted-foreground">{n.message}</p>
                          <p className="mt-1 text-[10px] text-muted-foreground">{formatDate(n.created_at)}</p>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>

            <Button variant="outline" size="sm" onClick={logout} className="hidden md:inline-flex">
              <LogOut className="h-3.5 w-3.5" /> Sign Out
            </Button>
          </div>
        </header>

        <main className="flex-1 p-4 md:p-6">{children}</main>
      </div>
    </div>
  );
}
