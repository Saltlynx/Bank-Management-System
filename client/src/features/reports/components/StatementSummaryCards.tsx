import { formatMoney } from "../../../lib/format";
import type { StatementSummary } from "../types";

export function StatementSummaryCards({ summary }: { summary: StatementSummary }) {
  const items = [
    { label: "Opening balance", value: formatMoney(summary.opening_balance), tone: "" },
    { label: "Total in", value: formatMoney(summary.total_credits), tone: "text-green-700" },
    { label: "Total out", value: formatMoney(summary.total_debits), tone: "text-red-700" },
    { label: "Closing balance", value: formatMoney(summary.closing_balance), tone: "" },
  ];

  return (
    <dl className="grid grid-cols-2 gap-4 lg:grid-cols-4">
      {items.map((item) => (
        <div key={item.label} className="rounded-xl bg-white p-4 shadow">
          <dt className="text-sm text-slate-500">{item.label}</dt>
          <dd className={`mt-1 text-lg font-semibold tabular-nums ${item.tone}`}>
            {item.value}
          </dd>
        </div>
      ))}
    </dl>
  );
}
