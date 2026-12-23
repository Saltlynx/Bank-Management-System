import { keepPreviousData, useQuery } from "@tanstack/react-query";

import { fetchStatement } from "./api";

export const STATEMENT_PAGE_SIZE = 20;

export function useStatement(
  accountId: string | null,
  dateFrom: string,
  dateTo: string,
  page: number,
  enabled: boolean,
) {
  return useQuery({
    queryKey: ["statement", accountId, dateFrom, dateTo, page],
    queryFn: () =>
      fetchStatement(
        accountId as string,
        dateFrom,
        dateTo,
        STATEMENT_PAGE_SIZE,
        page * STATEMENT_PAGE_SIZE,
      ),
    enabled: enabled && accountId !== null,
    placeholderData: keepPreviousData,
  });
}
