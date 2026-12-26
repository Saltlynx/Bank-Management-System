import { apiClient } from "../../lib/api-client";
import type { Customer, CustomerCreateRequest, KycStatus } from "./types";

export async function fetchCustomers(
  search: string,
  limit: number,
  offset: number,
  kycStatus: KycStatus | "",
): Promise<Customer[]> {
  const { data } = await apiClient.get<Customer[]>("/customers", {
    params: {
      q: search || undefined,
      kyc_status: kycStatus || undefined,
      limit,
      offset,
    },
  });

  return data;
}

export async function fetchCustomer(id: string): Promise<Customer> {
  const { data } = await apiClient.get<Customer>(`/customers/${id}`);
  return data;
}

export async function createCustomer(
  body: CustomerCreateRequest,
): Promise<Customer> {
  const { data } = await apiClient.post<Customer>("/customers", body);
  return data;
}

export async function submitKyc(id: string): Promise<Customer> {
  const { data } = await apiClient.post<Customer>(
    `/customers/${id}/submit-kyc`,
  );
  return data;
}

export async function setKycStatus(
  id: string,
  status: KycStatus,
  note?: string,
): Promise<Customer> {
  const { data } = await apiClient.patch<Customer>(`/customers/${id}/kyc`, {
    kyc_status: status,
    note,
  });

  return data;
}

export async function sendActivation(id: string): Promise<string> {
  const { data } = await apiClient.post<{ message: string }>(
    `/customers/${id}/send-activation`,
  );

  return data.message;
}

