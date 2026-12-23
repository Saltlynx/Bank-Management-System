import { formatDateTime, formatMoney } from "../../../lib/format";
import type { LedgerEntry } from "../types";

export function StatementTable({ entries }: { entries: LedgerEntry[] }) {
  return (
    <div className="overflow-x-auto rounded-xl bg-white shadow">
      <table className="w-full text-left text-sm">
        <thead className="border-b border-slate-200 text-slate-500">
          <tr>
            <th className="px-4 py-3 font-medium">Date</th>
            <th className="px-4 py-3 font-medium">Description</th>
            <th className="px-4 py-3 text-right font-medium">Amount</th>
            <th className="px-4 py-3 text-right font-medium">Balance</th>
          </tr>
        </thead>
        <tbody>
          {entries.map((entry) => {
            const credit = entry.entry_type === "credit";
            return (
              <tr key={entry.id} className="border-b border-slate-100 last:border-0">
                <td className="px-4 py-3 text-slate-600">{formatDateTime(entry.created_at)}</td>
                <td className="px-4 py-3">{entry.description}</td>
                <td
                  className={`px-4 py-3 text-right font-medium tabular-nums ${
                    credit ? "text-green-700" : "text-red-700"
                  }`}
                >
                  {credit ? "+" : "-"}
                  {formatMoney(entry.amount)}
                </td>
                <td className="px-4 py-3 text-right tabular-nums">
                  {entry.balance_after ? formatMoney(entry.balance_after) : ""}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
