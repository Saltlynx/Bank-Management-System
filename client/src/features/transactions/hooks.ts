import { keepPreviousData, useQuery } from "@tanstack/react-query";

import { fetchAccountTransactions } from "./api";

export const TRANSACTIONS_PAGE_SIZE = 20;

export function useAccountTransactions(accountId: string | null, page: number) {
  return useQuery({
    queryKey: ["transactions", accountId, page],
    queryFn: () =>
      fetchAccountTransactions(
        accountId as string,
        TRANSACTIONS_PAGE_SIZE,
        page * TRANSACTIONS_PAGE_SIZE,
      ),
    enabled: accountId !== null,
    placeholderData: keepPreviousData,
  });
}

