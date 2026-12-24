import { keepPreviousData, useQuery } from "@tanstack/react-query";

import { fetchCustomerAccounts } from "../accounts/api";
import { fetchCustomer, fetchCustomers } from "./api";
import type { KycStatus } from "./types";

export const CUSTOMERS_PAGE_SIZE = 20;

export function useCustomers(search: string, page: number, kycStatus: KycStatus | "") {
  return useQuery({
    queryKey: ["customers", "list", search, page, kycStatus],
    queryFn: () =>
      fetchCustomers(search, CUSTOMERS_PAGE_SIZE, page * CUSTOMERS_PAGE_SIZE, kycStatus),
    placeholderData: keepPreviousData,
  });
}

export function useCustomer(id: string) {
  return useQuery({
    queryKey: ["customers", "detail", id],
    queryFn: () => fetchCustomer(id),
  });
}

export function useCustomerAccounts(id: string) {
  return useQuery({
    queryKey: ["customer-accounts", id],
    queryFn: () => fetchCustomerAccounts(id),
  });
}
