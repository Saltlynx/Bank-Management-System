import { apiClient } from "../../lib/api-client";
import type { Customer, CustomerCreateRequest, KycStatus } from "./types";

export async function fetchCustomers(
  search: string,
  limit: number,
  offset: number,
): Promise<Customer[]> {
  const { data } = await apiClient.get<Customer[]>("/customers", {
    params: { q: search || undefined, limit, offset },
  });
  return data;
}

export async function fetchCustomer(id: string): Promise<Customer> {
  const { data } = await apiClient.get<Customer>(`/customers/${id}`);
  return data;
}

export async function createCustomer(body: CustomerCreateRequest): Promise<Customer> {
  const { data } = await apiClient.post<Customer>("/customers", body);
  return data;
}

export async function setKycStatus(id: string, status: KycStatus): Promise<Customer> {
  const { data } = await apiClient.patch<Customer>(`/customers/${id}/kyc`, {
    kyc_status: status,
  });
  return data;
}
