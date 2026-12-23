import { Badge } from "../../../components/ui/Badge";
import { capitalize, formatDateTime, formatMoney } from "../../../lib/format";
import type { Transaction, TransactionStatus } from "../types";

const STATUS_TONES = {
  completed: "green",
  pending: "amber",
  failed: "slate",
  reversed: "slate",
} as const satisfies Record<TransactionStatus, "green" | "amber" | "slate">;

export function TransactionsTable({
  transactions,
  accountId,
}: {
  transactions: Transaction[];
  accountId: string;
}) {
  return (
    <div className="overflow-x-auto rounded-xl bg-white shadow">
      <table className="w-full text-left text-sm">
        <thead className="border-b border-slate-200 text-slate-500">
          <tr>
            <th className="px-4 py-3 font-medium">Date</th>
            <th className="px-4 py-3 font-medium">Type</th>
            <th className="px-4 py-3 font-medium">Description</th>
            <th className="px-4 py-3 font-medium">Status</th>
            <th className="px-4 py-3 text-right font-medium">Amount</th>
          </tr>
        </thead>
        <tbody>
          {transactions.map((t) => {
            const incoming = t.destination_account_id === accountId;
            return (
              <tr key={t.id} className="border-b border-slate-100 last:border-0">
                <td className="px-4 py-3 text-slate-600">{formatDateTime(t.created_at)}</td>
                <td className="px-4 py-3">{capitalize(t.transaction_type)}</td>
                <td className="px-4 py-3 text-slate-600">{t.description}</td>
                <td className="px-4 py-3">
                  <Badge tone={STATUS_TONES[t.status]}>{capitalize(t.status)}</Badge>
                </td>
                <td
                  className={`px-4 py-3 text-right font-medium tabular-nums ${
                    incoming ? "text-green-700" : "text-red-700"
                  }`}
                >
                  {incoming ? "+" : "-"}
                  {formatMoney(t.amount)}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
