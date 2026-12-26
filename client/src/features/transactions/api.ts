import { apiClient } from "../../lib/api-client";
import type {
  CashKind,
  CashRequest,
  Transaction,
  TransferRequest,
} from "./types";

export async function createTransfer(
  body: TransferRequest,
  idempotencyKey: string,
  stepUpCode?: string,
): Promise<Transaction> {
  const headers: Record<string, string> = {
    "Idempotency-Key": idempotencyKey,
  };

  if (stepUpCode) {
    headers["X-Step-Up-Code"] = stepUpCode;
  }

  const { data } = await apiClient.post<Transaction>(
    "/transactions/transfer",
    body,
    { headers },
  );

  return data;
}

export async function requestStepUp(
  body: TransferRequest,
): Promise<string> {
  const { data } = await apiClient.post<{ message: string }>(
    "/transactions/transfer/step-up",
    body,
  );

  return data.message;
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
  const { data } = await apiClient.post<Transaction>(
    `/transactions/${kind}`,
    body,
    {
      headers: { "Idempotency-Key": idempotencyKey },
    },
  );

  return data;
}

