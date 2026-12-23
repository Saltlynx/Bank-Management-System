import { apiClient } from "../../lib/api-client";
import type { Account } from "./types";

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
