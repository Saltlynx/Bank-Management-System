import { keepPreviousData, useQuery } from "@tanstack/react-query";

import { fetchCustomerAccounts } from "../accounts/api";
import { fetchCustomer, fetchCustomers } from "./api";

export const CUSTOMERS_PAGE_SIZE = 20;

export function useCustomers(search: string, page: number) {
  return useQuery({
    queryKey: ["customers", "list", search, page],
    queryFn: () =>
      fetchCustomers(search, CUSTOMERS_PAGE_SIZE, page * CUSTOMERS_PAGE_SIZE),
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
