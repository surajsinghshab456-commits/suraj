"use client";

import React, { useEffect, useState } from "react";
import { UserPlus } from "lucide-react";
import { toast } from "sonner";
import { AppShell } from "@/components/AppShell";
import { api } from "@/services/api";
import { formatDate, formatLabel } from "@/lib/utils";
import type { User, UserRole } from "@/types";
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
} from "@/components/ui/primitives";

interface AuditEntry {
  id: number;
  actor_name: string;
  action: string;
  entity_type: string;
  entity_id: string;
  created_at: string;
}

export default function AdminUsersPage() {
  const [users, setUsers] = useState<User[]>([]);
  const [logs, setLogs] = useState<AuditEntry[]>([]);
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("Officer@1234");
  const [role, setRole] = useState<UserRole>("loan_officer");

  const load = async () => {
    const [uData, lData] = await Promise.all([
      api.get<User[]>("/users"),
      api.get<AuditEntry[]>("/users/audit-logs?limit=30"),
    ]);
    setUsers(uData);
    setLogs(lData);
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/users", { full_name: fullName, email, password, role });
      toast.success("User account created");
      setFullName("");
      setEmail("");
      await load();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to create user");
    }
  };

  const toggleStatus = async (u: User) => {
    try {
      await api.put(`/users/${u.id}`, { is_active: !u.is_active });
      toast.success(`Account ${!u.is_active ? "activated" : "disabled"}`);
      await load();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Update failed");
    }
  };

  return (
    <AppShell
      allowedRoles={["admin"]}
      title="User Management & Audit Logs"
      subtitle="Manage roles, account activation status, and review system audit trails"
    >
      <div className="space-y-6">
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <Card className="lg:col-span-4">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <UserPlus className="h-4 w-4 text-[#2563EB]" /> Provision Account
              </CardTitle>
              <CardDescription>Create Administrator, Loan Officer, or Customer accounts</CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleCreate} className="space-y-3">
                <div className="space-y-1">
                  <Label>Full Name</Label>
                  <Input required value={fullName} onChange={(e) => setFullName(e.target.value)} />
                </div>
                <div className="space-y-1">
                  <Label>Email</Label>
                  <Input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
                </div>
                <div className="space-y-1">
                  <Label>Initial Password</Label>
                  <Input type="password" required value={password} onChange={(e) => setPassword(e.target.value)} />
                </div>
                <div className="space-y-1">
                  <Label>Role</Label>
                  <SelectInput value={role} onChange={(e) => setRole(e.target.value as UserRole)}>
                    <option value="loan_officer">Loan Officer</option>
                    <option value="customer">Customer</option>
                    <option value="admin">Administrator</option>
                  </SelectInput>
                </div>
                <Button type="submit" variant="secondary" className="w-full">
                  Create User
                </Button>
              </form>
            </CardContent>
          </Card>

          <Card className="lg:col-span-8">
            <CardHeader>
              <CardTitle>Platform Accounts ({users.length})</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="max-h-96 overflow-auto rounded-xl border border-border">
                <table className="w-full text-left text-xs">
                  <thead className="sticky top-0 bg-muted/95 text-muted-foreground">
                    <tr>
                      <th className="px-4 py-2.5 font-semibold">Name</th>
                      <th className="px-4 py-2.5 font-semibold">Email</th>
                      <th className="px-4 py-2.5 font-semibold">Role</th>
                      <th className="px-4 py-2.5 font-semibold">Status</th>
                      <th className="px-4 py-2.5 text-right font-semibold">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border">
                    {users.map((u) => (
                      <tr key={u.id} className="hover:bg-muted/40">
                        <td className="px-4 py-2.5 font-medium">{u.full_name}</td>
                        <td className="px-4 py-2.5 text-muted-foreground">{u.email}</td>
                        <td className="px-4 py-2.5">
                          <Badge variant="info">{formatLabel(u.role)}</Badge>
                        </td>
                        <td className="px-4 py-2.5">
                          <Badge variant={u.is_active ? "success" : "danger"}>
                            {u.is_active ? "Active" : "Disabled"}
                          </Badge>
                        </td>
                        <td className="px-4 py-2.5 text-right">
                          <Button variant="outline" size="sm" onClick={() => toggleStatus(u)}>
                            {u.is_active ? "Disable" : "Activate"}
                          </Button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </CardContent>
          </Card>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>System Audit Logs</CardTitle>
            <CardDescription>Recent administrative, underwriting, and security events</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="max-h-72 overflow-auto rounded-xl border border-border">
              <table className="w-full text-left text-xs">
                <thead className="sticky top-0 bg-muted/95 text-muted-foreground">
                  <tr>
                    <th className="px-4 py-2.5 font-semibold">Timestamp</th>
                    <th className="px-4 py-2.5 font-semibold">Actor</th>
                    <th className="px-4 py-2.5 font-semibold">Action</th>
                    <th className="px-4 py-2.5 font-semibold">Entity</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {logs.map((l) => (
                    <tr key={l.id}>
                      <td className="px-4 py-2 text-muted-foreground">{formatDate(l.created_at)}</td>
                      <td className="px-4 py-2 font-medium">{l.actor_name}</td>
                      <td className="px-4 py-2 font-mono">{l.action}</td>
                      <td className="px-4 py-2">
                        {l.entity_type} #{l.entity_id}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      </div>
    </AppShell>
  );
}
