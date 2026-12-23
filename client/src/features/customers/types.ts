export type KycStatus = "pending" | "verified" | "rejected";

export interface Customer {
  id: string;
  user_id: string | null;
  first_name: string;
  last_name: string;
  date_of_birth: string;
  national_id: string;
  phone: string;
  address: string;
  kyc_status: KycStatus;
  created_at: string;
}

export interface CustomerCreateRequest {
  first_name: string;
  last_name: string;
  date_of_birth: string;
  national_id: string;
  phone: string;
  address: string;
}
