export type AccountType = "savings" | "checking";
export type AccountStatus = "active" | "frozen" | "closed";

export interface Account {
  id: string;
  customer_id: string;
  account_number: string;
  account_type: AccountType;
  status: AccountStatus;
  balance: string; // a decimal string such as "1250.50", never a number
  created_at: string;
}

export interface AccountLookup {
  id: string;
  account_number: string;
}
