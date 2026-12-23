import { useState } from "react";

import { getErrorMessage } from "../../../lib/errors";
import { canViewAllAccounts } from "../../../lib/permissions";
import { useAuth } from "../../auth/hooks";
import { AccountsTable } from "../components/AccountsTable";
import { PAGE_SIZE, useAccounts } from "../hooks";

export default function AccountsPage() {
  const { user } = useAuth();
  const [page, setPage] = useState(0);
  const { data, isPending, isError, error, isPlaceholderData } = useAccounts(page);

  const seesAll = user !== null && canViewAllAccounts(user.role);
  const hasNextPage = seesAll && (data?.length ?? 0) === PAGE_SIZE;

  return (
    <section>
      <h1 className="text-2xl font-bold text-slate-800">
        {seesAll ? "Accounts" : "My accounts"}
      </h1>

      <div className="mt-6">
        {isPending && <p className="text-slate-600">Loading accounts...</p>}

        {isError && (
          <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">
            {getErrorMessage(error)}
          </p>
        )}

        {data && data.length === 0 && (
          <p className="rounded-xl bg-white p-6 text-slate-600 shadow">
            {page > 0
              ? "No more accounts."
              : seesAll
                ? "There are no accounts yet."
                : "You have no accounts yet. Ask a teller to open one for you."}
          </p>
        )}

        {data && data.length > 0 && <AccountsTable accounts={data} />}
      </div>

      {seesAll && (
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
      )}
    </section>
  );
}
