import { useState } from "react";
import { useSearchParams } from "react-router-dom";

import { getErrorMessage } from "../../../lib/errors";
import { formatMoney } from "../../../lib/format";
import { useAccounts } from "../../accounts/hooks";
import { TransactionsTable } from "../components/TransactionsTable";
import { TRANSACTIONS_PAGE_SIZE, useAccountTransactions } from "../hooks";

export default function TransactionsPage() {
  const accounts = useAccounts(0);
  const [params, setParams] = useSearchParams();
  const [page, setPage] = useState(0);

  const list = accounts.data ?? [];
  const requested = params.get("account");
  const accountId = requested ?? list[0]?.id ?? null;
  const listed = list.some((account) => account.id === accountId);

  const { data, isPending, isError, error, isPlaceholderData } = useAccountTransactions(
    accountId,
    page,
  );
  const hasNextPage = (data?.length ?? 0) === TRANSACTIONS_PAGE_SIZE;

  function chooseAccount(id: string) {
    setPage(0);
    setParams({ account: id });
  }

  return (
    <section>
      <h1 className="text-2xl font-bold text-slate-800">Transactions</h1>

      {accounts.isPending && <p className="mt-6 text-slate-600">Loading accounts...</p>}

      {accounts.isSuccess && accountId === null && (
        <p className="mt-6 rounded-xl bg-white p-6 text-slate-600 shadow">
          There are no accounts to show.
        </p>
      )}

      {accountId !== null && (
        <>
          <div className="mt-4">
            <label htmlFor="account" className="block text-sm font-medium text-slate-700">
              Account
            </label>
            <select
              id="account"
              value={accountId}
              onChange={(e) => chooseAccount(e.target.value)}
              className="mt-1 w-full max-w-md rounded-lg border border-slate-300 px-3 py-2"
            >
              {!listed && <option value={accountId}>Selected account</option>}
              {list.map((account) => (
                <option key={account.id} value={account.id}>
                  {account.account_number} ({formatMoney(account.balance)})
                </option>
              ))}
            </select>
          </div>

          <div className="mt-6">
            {isPending && <p className="text-slate-600">Loading transactions...</p>}

            {isError && (
              <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">
                {getErrorMessage(error)}
              </p>
            )}

            {data && data.length === 0 && (
              <p className="rounded-xl bg-white p-6 text-slate-600 shadow">
                {page > 0 ? "No more transactions." : "No transactions yet."}
              </p>
            )}

            {data && data.length > 0 && (
              <TransactionsTable transactions={data} accountId={accountId} />
            )}
          </div>

          <div className="mt-4 flex items-center gap-3">
            <button
              type="button"
              disabled={page === 0 || isPlaceholderData}
              onClick={() => setPage((p) => p - 1)}
              className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm hover:bg-slate-100 disabled:opacity-50"
            >
              Previous
            </button>
            <span className="text-sm text-slate-600">Page {page + 1}</span>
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
    </section>
  );
}
