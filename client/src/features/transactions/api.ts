import { apiClient } from "../../lib/api-client";
import type { CashKind, CashRequest, Transaction, TransferRequest } from "./types";

export async function createTransfer(
  body: TransferRequest,
  idempotencyKey: string,
): Promise<Transaction> {
  const { data } = await apiClient.post<Transaction>("/transactions/transfer", body, {
    headers: { "Idempotency-Key": idempotencyKey },
  });
  return data;
}

export async function fetchAccountTransactions(
  accountId: string,
  limit: number,
  offset: number,
): Promise<Transaction[]> {
  const { data } = await apiClient.get<Transaction[]>(
    `/transactions/accounts/${accountId}`,
    { params: { limit, offset } },
  );
  return data;
}

export async function createCashOperation(
  kind: CashKind,
  body: CashRequest,
  idempotencyKey: string,
): Promise<Transaction> {
  const { data } = await apiClient.post<Transaction>(`/transactions/${kind}`, body, {
    headers: { "Idempotency-Key": idempotencyKey },
  });
  return data;
}
