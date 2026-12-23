export type EntryType = "debit" | "credit";

export interface LedgerEntry {
  id: string;
  journal_id: string;
  account_id: string | null;
  entry_type: EntryType;
  amount: string;
  balance_after: string | null;
  description: string;
  created_at: string;
}

export interface StatementSummary {
  opening_balance: string;
  total_credits: string;
  total_debits: string;
  closing_balance: string;
  entry_count: number;
}

export interface AccountStatement {
  account_id: string;
  account_number: string;
  date_from: string;
  date_to: string;
  generated_at: string;
  summary: StatementSummary;
  entries: LedgerEntry[];
}
