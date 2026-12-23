import type { Role } from "../features/auth/types";

const STAFF_ROLES: readonly Role[] = ["teller", "manager", "admin"];

export function isStaff(role: Role): boolean {
  return STAFF_ROLES.includes(role);
}

export function canViewAllAccounts(role: Role): boolean {
  return isStaff(role);
}

export function canVerifyKyc(role: Role): boolean {
  return role === "manager" || role === "admin";
}
