import { useState } from "react";
import { useSearchParams } from "react-router-dom";

import { getErrorMessage } from "../../../lib/errors";
import { formatMoney, utcDate } from "../../../lib/format";
import { useAccounts } from "../../accounts/hooks";
import { StatementSummaryCards } from "../components/StatementSummaryCards";
import { StatementTable } from "../components/StatementTable";
import { STATEMENT_PAGE_SIZE, useStatement } from "../hooks";

const MAX_RANGE_DAYS = 365;
const inputClass = "mt-1 rounded-lg border border-slate-300 px-3 py-2";

function rangeProblem(from: string, to: string): string | null {
  if (!from || !to) {
    return "Choose both dates.";
  }
  if (from > to) {
    return "The start date must not be after the end date.";
  }
  const days = (Date.parse(`${to}T00:00:00Z`) - Date.parse(`${from}T00:00:00Z`)) / 86_400_000;
  if (days > MAX_RANGE_DAYS) {
    return "A statement can cover at most one year.";
  }
  return null;
}

export default function StatementPage() {
  const accounts = useAccounts(0);
  const [params, setParams] = useSearchParams();
  const [from, setFrom] = useState(() => utcDate(-29));
  const [to, setTo] = useState(() => utcDate(0));
  const [page, setPage] = useState(0);

  const list = accounts.data ?? [];
  const accountId = params.get("account") ?? list[0]?.id ?? null;
  const listed = list.some((account) => account.id === accountId);

  const problem = rangeProblem(from, to);
  const { data, isPending, isError, error, isPlaceholderData } = useStatement(
    accountId,
    from,
    to,
    page,
    problem === null,
  );
  const hasNextPage = data ? (page + 1) * STATEMENT_PAGE_SIZE < data.summary.entry_count : false;

  return (
    <section>
      <h1 className="text-2xl font-bold text-slate-800">Statement</h1>

      {accounts.isPending && <p className="mt-6 text-slate-600">Loading accounts...</p>}

      {accounts.isSuccess && accountId === null && (
        <p className="mt-6 rounded-xl bg-white p-6 text-slate-600 shadow">
          There are no accounts to show.
        </p>
      )}

      {accountId !== null && (
        <>
          <div className="mt-4 flex flex-wrap items-end gap-4">
            <div>
              <label htmlFor="account" className="block text-sm font-medium text-slate-700">
                Account
              </label>
              <select
                id="account"
                value={accountId}
                onChange={(e) => {
                  setPage(0);
                  setParams({ account: e.target.value });
                }}
                className={`${inputClass} w-full min-w-64`}
              >
                {!listed && <option value={accountId}>Selected account</option>}
                {list.map((account) => (
                  <option key={account.id} value={account.id}>
                    {account.account_number} ({formatMoney(account.balance)})
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="from" className="block text-sm font-medium text-slate-700">
                From
              </label>
              <input
                id="from"
                type="date"
                value={from}
                onChange={(e) => {
                  setPage(0);
                  setFrom(e.target.value);
                }}
                className={inputClass}
              />
            </div>
            <div>
              <label htmlFor="to" className="block text-sm font-medium text-slate-700">
                To
              </label>
              <input
                id="to"
                type="date"
                value={to}
                onChange={(e) => {
                  setPage(0);
                  setTo(e.target.value);
                }}
                className={inputClass}
              />
            </div>
          </div>
          <p className="mt-2 text-xs text-slate-500">Days are counted in UTC.</p>

          <div className="mt-6 space-y-6">
            {problem && (
              <p role="alert" className="rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-800">
                {problem}
              </p>
            )}

            {!problem && isPending && <p className="text-slate-600">Loading statement...</p>}

            {!problem && isError && (
              <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">
                {getErrorMessage(error)}
              </p>
            )}

            {!problem && data && (
              <>
                <StatementSummaryCards summary={data.summary} />

                {data.entries.length === 0 ? (
                  <p className="rounded-xl bg-white p-6 text-slate-600 shadow">
                    {page > 0 ? "No more entries." : "No entries in this period."}
                  </p>
                ) : (
                  <StatementTable entries={data.entries} />
                )}

                <div className="flex items-center gap-3">
                  <button
                    type="button"
                    disabled={page === 0 || isPlaceholderData}
                    onClick={() => setPage((p) => p - 1)}
                    className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm hover:bg-slate-100 disabled:opacity-50"
                  >
                    Previous
                  </button>
                  <span className="text-sm text-slate-600">
                    Page {page + 1} of {Math.max(1, Math.ceil(data.summary.entry_count / STATEMENT_PAGE_SIZE))}
                  </span>
                  <button
                    type="button"
                    disabled={!hasNextPage || isPlaceholderData}
                    onClick={() => setPage((p) => p + 1)}
                    className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm hover:bg-slate-100 disabled:opacity-50"
                  >
                    Next
                  </button>
                </div>
              </>
            )}
          </div>
        </>
      )}
    </section>
  );
}
