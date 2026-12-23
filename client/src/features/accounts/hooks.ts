import { keepPreviousData, useQuery } from "@tanstack/react-query";

import { canViewAllAccounts } from "../../lib/permissions";
import { useAuth } from "../auth/hooks";
import { fetchAllAccounts, fetchMyAccounts } from "./api";

export const PAGE_SIZE = 20;

// Staff see every account (paged). Customers see only their own.
export function useAccounts(page: number) {
  const { user } = useAuth();
  const seesAll = user !== null && canViewAllAccounts(user.role);

  return useQuery({
    queryKey: ["accounts", seesAll ? "all" : "mine", seesAll ? page : 0],
    queryFn: () =>
      seesAll ? fetchAllAccounts(PAGE_SIZE, page * PAGE_SIZE) : fetchMyAccounts(),
    enabled: user !== null,
    placeholderData: keepPreviousData,
  });
}
