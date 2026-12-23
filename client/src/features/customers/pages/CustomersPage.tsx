import { useState } from "react";
import { Link } from "react-router-dom";

import { useDebouncedValue } from "../../../hooks/useDebounce";
import { getErrorMessage } from "../../../lib/errors";
import { CustomersTable } from "../components/CustomersTable";
import { CUSTOMERS_PAGE_SIZE, useCustomers } from "../hooks";

export default function CustomersPage() {
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(0);
  const term = useDebouncedValue(search.trim());

  const { data, isPending, isError, error, isPlaceholderData } = useCustomers(term, page);
  const hasNextPage = (data?.length ?? 0) === CUSTOMERS_PAGE_SIZE;

  return (
    <section>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-bold text-slate-800">Customers</h1>
        <Link
          to="/customers/new"
          className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
        >
          Register customer
        </Link>
      </div>

      <div className="mt-4">
        <label htmlFor="search" className="block text-sm font-medium text-slate-700">
          Search by name or national ID
        </label>
        <input
          id="search"
          type="search"
          maxLength={100}
          autoComplete="off"
          value={search}
          onChange={(e) => {
            setSearch(e.target.value);
            setPage(0);
          }}
          className="mt-1 w-full max-w-md rounded-lg border border-slate-300 px-3 py-2"
        />
      </div>

      <div className="mt-6">
        {isPending && <p className="text-slate-600">Loading customers...</p>}

        {isError && (
          <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">
            {getErrorMessage(error)}
          </p>
        )}

        {data && data.length === 0 && (
          <p className="rounded-xl bg-white p-6 text-slate-600 shadow">
            {page > 0
              ? "No more customers."
              : term
                ? "No customers match your search."
                : "There are no customers yet."}
          </p>
        )}

        {data && data.length > 0 && <CustomersTable customers={data} />}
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
    </section>
  );
}
