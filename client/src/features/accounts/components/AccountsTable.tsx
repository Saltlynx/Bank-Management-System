
import { Link } from "react-router-dom";

import { capitalize, formatDate, formatMoney } from "../../../lib/format";
import type { Account } from "../types";
import { AccountStatusBadge } from "./AccountStatusBadge";

export function AccountsTable({ accounts }: { accounts: Account[] }) {
  return (
    <div className="overflow-x-auto rounded-xl bg-white shadow">
      <table className="w-full text-left text-sm">
        <thead className="border-b border-slate-200 text-slate-500">
          <tr>
            <th className="px-4 py-3 font-medium">Account number</th>
            <th className="px-4 py-3 font-medium">Type</th>
            <th className="px-4 py-3 font-medium">Status</th>
            <th className="px-4 py-3 text-right font-medium">Balance</th>
            <th className="px-4 py-3 font-medium">Opened</th>
            <th className="px-4 py-3 font-medium">Activity</th>
          </tr>
        </thead>

        <tbody>
          {accounts.map((account) => (
            <tr
              key={account.id}
              className="border-b border-slate-100 last:border-0"
            >
              <td className="px-4 py-3 font-mono">
                {account.account_number}
              </td>

              <td className="px-4 py-3">
                {capitalize(account.account_type)}
              </td>

              <td className="px-4 py-3">
                <AccountStatusBadge status={account.status} />
              </td>

              <td className="px-4 py-3 text-right font-medium tabular-nums">
                {formatMoney(account.balance)}
              </td>

              <td className="px-4 py-3 text-slate-600">
                {formatDate(account.created_at)}
              </td>

              <td className="space-x-3 px-4 py-3">
                <Link
                  to={`/transactions?account=${account.id}`}
                  className="text-blue-600 hover:underline"
                >
                  History
                </Link>

                <Link
                  to={`/statement?account=${account.id}`}
                  className="text-blue-600 hover:underline"
                >
                  Statement
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

