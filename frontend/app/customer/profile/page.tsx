"use client";

import React, { useEffect, useState } from "react";
import { toast } from "sonner";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/hooks/useAuth";
import { api } from "@/services/api";
import {
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  Input,
  Label,
  SelectInput,
} from "@/components/ui/primitives";

export default function CustomerProfilePage() {
  const { user, refreshUser } = useAuth();
  const prof = user?.customer_profile;

  const [fullName, setFullName] = useState(user?.full_name || "");
  const [phone, setPhone] = useState(user?.phone || "");
  const [age, setAge] = useState(prof?.age || 30);
  const [residentialStatus, setResidentialStatus] = useState(prof?.residential_status || "rented");
  const [employmentType, setEmploymentType] = useState(prof?.employment_type || "salaried");
  const [empDuration, setEmpDuration] = useState(prof?.employment_duration_months || 24);
  const [monthlyIncome, setMonthlyIncome] = useState(Number(prof?.monthly_income || 5000));
  const [monthlyExpenses, setMonthlyExpenses] = useState(Number(prof?.monthly_expenses || 2000));
  const [existingEmi, setExistingEmi] = useState(Number(prof?.existing_monthly_emi || 0));
  const [address, setAddress] = useState(prof?.address || "");

  useEffect(() => {
    if (!user) return;
    const p = user.customer_profile;
    setFullName(user.full_name || "");
    setPhone(user.phone || "");
    if (p) {
      setAge(p.age);
      setResidentialStatus(p.residential_status);
      setEmploymentType(p.employment_type);
      setEmpDuration(p.employment_duration_months);
      setMonthlyIncome(Number(p.monthly_income));
      setMonthlyExpenses(Number(p.monthly_expenses));
      setExistingEmi(Number(p.existing_monthly_emi));
      setAddress(p.address || "");
    }
  }, [user]);

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.put("/auth/profile", {
        full_name: fullName,
        phone,
        age: Number(age),
        residential_status: residentialStatus,
        employment_type: employmentType,
        employment_duration_months: Number(empDuration),
        monthly_income: Number(monthlyIncome),
        monthly_expenses: Number(monthlyExpenses),
        existing_monthly_emi: Number(existingEmi),
        address,
      });
      await refreshUser();
      toast.success("Profile updated successfully");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to update profile");
    }
  };

  const handlePasswordChange = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/auth/change-password", {
        current_password: currentPassword,
        new_password: newPassword,
      });
      toast.success("Password updated");
      setCurrentPassword("");
      setNewPassword("");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Password change failed");
    }
  };

  return (
    <AppShell
      allowedRoles={["customer"]}
      title="My Borrower Profile"
      subtitle="Update permitted personal and financial details"
    >
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-8">
          <CardHeader>
            <CardTitle>Personal &amp; Financial Profile</CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSaveProfile} className="space-y-3.5">
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div className="space-y-1">
                  <Label>Full Name</Label>
                  <Input value={fullName} onChange={(e) => setFullName(e.target.value)} />
                </div>
                <div className="space-y-1">
                  <Label>Phone</Label>
                  <Input value={phone} onChange={(e) => setPhone(e.target.value)} />
                </div>
              </div>
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                <div className="space-y-1">
                  <Label>Age</Label>
                  <Input type="number" value={age} onChange={(e) => setAge(Number(e.target.value))} />
                </div>
                <div className="space-y-1">
                  <Label>Residential Status</Label>
                  <SelectInput value={residentialStatus} onChange={(e) => setResidentialStatus(e.target.value)}>
                    <option value="rented">Rented</option>
                    <option value="owned">Owned</option>
                    <option value="mortgaged">Mortgaged</option>
                    <option value="living_with_family">Living with Family</option>
                  </SelectInput>
                </div>
                <div className="space-y-1">
                  <Label>Employment Type</Label>
                  <SelectInput value={employmentType} onChange={(e) => setEmploymentType(e.target.value)}>
                    <option value="salaried">Salaried</option>
                    <option value="self_employed">Self-Employed</option>
                    <option value="business_owner">Business Owner</option>
                    <option value="freelancer">Freelancer</option>
                    <option value="student">Student</option>
                  </SelectInput>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                <div className="space-y-1">
                  <Label>Tenure (mo)</Label>
                  <Input type="number" value={empDuration} onChange={(e) => setEmpDuration(Number(e.target.value))} />
                </div>
                <div className="space-y-1">
                  <Label>Monthly Income ($)</Label>
                  <Input type="number" value={monthlyIncome} onChange={(e) => setMonthlyIncome(Number(e.target.value))} />
                </div>
                <div className="space-y-1">
                  <Label>Monthly Expenses ($)</Label>
                  <Input type="number" value={monthlyExpenses} onChange={(e) => setMonthlyExpenses(Number(e.target.value))} />
                </div>
                <div className="space-y-1">
                  <Label>Existing EMI ($)</Label>
                  <Input type="number" value={existingEmi} onChange={(e) => setExistingEmi(Number(e.target.value))} />
                </div>
              </div>
              <div className="space-y-1">
                <Label>Address</Label>
                <Input value={address} onChange={(e) => setAddress(e.target.value)} />
              </div>
              <Button type="submit" variant="secondary">
                Save Profile Changes
              </Button>
            </form>
          </CardContent>
        </Card>

        <Card className="lg:col-span-4">
          <CardHeader>
            <CardTitle>Change Password</CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handlePasswordChange} className="space-y-3">
              <div className="space-y-1">
                <Label>Current Password</Label>
                <Input
                  type="password"
                  required
                  value={currentPassword}
                  onChange={(e) => setCurrentPassword(e.target.value)}
                />
              </div>
              <div className="space-y-1">
                <Label>New Password (8+ chars)</Label>
                <Input
                  type="password"
                  required
                  minLength={8}
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                />
              </div>
              <Button type="submit" variant="primary" className="w-full">
                Update Password
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>
    </AppShell>
  );
}
