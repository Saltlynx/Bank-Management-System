import { apiClient } from "../../lib/api-client";
import type { Account, AccountLookup, AccountType } from "./types";

export async function fetchMyAccounts(): Promise<Account[]> {
  const { data } = await apiClient.get<Account[]>("/accounts/me");
  return data;
}

export async function fetchAllAccounts(limit: number, offset: number): Promise<Account[]> {
  const { data } = await apiClient.get<Account[]>("/accounts", {
    params: { limit, offset },
  });
  return data;
}

export async function lookupAccount(accountNumber: string): Promise<AccountLookup> {
  const { data } = await apiClient.get<AccountLookup>(
    `/accounts/lookup/${encodeURIComponent(accountNumber)}`,
  );
  return data;
}

export async function fetchCustomerAccounts(customerId: string): Promise<Account[]> {
  const { data } = await apiClient.get<Account[]>(`/accounts/customer/${customerId}`);
  return data;
}

export async function openAccount(
  customerId: string,
  accountType: AccountType,
): Promise<Account> {
  const { data } = await apiClient.post<Account>("/accounts", {
    customer_id: customerId,
    account_type: accountType,
  });
  return data;
}
