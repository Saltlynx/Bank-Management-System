import { apiClient } from "../../lib/api-client";
import type { AccountStatement } from "./types";

export async function fetchStatement(
  accountId: string,
  dateFrom: string,
  dateTo: string,
  limit: number,
  offset: number,
): Promise<AccountStatement> {
  const { data } = await apiClient.get<AccountStatement>(
    `/reports/accounts/${accountId}/statement`,
    { params: { date_from: dateFrom, date_to: dateTo, limit, offset } },
  );
  return data;
}
