export type TransactionType = "deposit" | "withdrawal" | "transfer";
export type TransactionStatus = "pending" | "completed" | "failed" | "reversed";

export interface Transaction {
  id: string;
  transaction_type: TransactionType;
  status: TransactionStatus;
  amount: string; // a decimal string, never a number
  source_account_id: string | null;
  destination_account_id: string | null;
  journal_id: string;
  description: string;
  created_by: string;
  created_at: string;
}

export interface TransferRequest {
  source_account_id: string;
  destination_account_id: string;
  amount: string;
  description: string;
}

export type CashKind = "deposit" | "withdraw";

export interface CashRequest {
  account_id: string;
  amount: string;
  description: string;
}
