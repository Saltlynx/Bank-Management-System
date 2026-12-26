export type KycStatus = "pending" | "submitted" | "verified" | "rejected";

export interface Customer {
  id: string;
  user_id: string | null;
  first_name: string;
  last_name: string;
  date_of_birth: string;
  national_id: string;
  phone: string;
  address: string;
  email: string | null;
  kyc_status: KycStatus;
  kyc_submitted_by: string | null;
  kyc_reviewed_by: string | null;
  kyc_note: string | null;
  created_at: string;
}

export interface CustomerCreateRequest {
  first_name: string;
  last_name: string;
  date_of_birth: string;
  national_id: string;
  phone: string;
  address: string;
  email?: string;
}

