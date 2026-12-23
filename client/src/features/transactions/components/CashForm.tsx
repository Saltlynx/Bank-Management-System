import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useRef, useState, type FormEvent } from "react";

import { getErrorMessage } from "../../../lib/errors";
import { formatMoney } from "../../../lib/format";
import { lookupAccount } from "../../accounts/api";
import type { AccountLookup } from "../../accounts/types";
import { createCashOperation } from "../api";
import type { CashKind, Transaction } from "../types";

const AMOUNT_PATTERN = /^\d{1,16}(\.\d{1,2})?$/;
const ACCOUNT_NUMBER_PATTERN = /^\d{12}$/;

const inputClass =
  "mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 focus:border-blue-500 focus:outline-none";

interface Review {
  kind: CashKind;
  account: AccountLookup;
  amount: string;
  description: string;
}

export function CashForm() {
  const queryClient = useQueryClient();
  const [kind, setKind] = useState<CashKind>("deposit");
  const [accountNumber, setAccountNumber] = useState("");
  const [amount, setAmount] = useState("");
  const [description, setDescription] = useState("");
  const [formError, setFormError] = useState<string | null>(null);
  const [review, setReview] = useState<Review | null>(null);
  const [done, setDone] = useState<{ kind: CashKind; transaction: Transaction } | null>(null);

  // The same operation always gets the same key, so a retry is safe.
  const attempt = useRef<{ signature: string; key: string } | null>(null);

  const lookup = useMutation({ mutationFn: lookupAccount });

  const operation = useMutation({
    mutationFn: ({ details, key }: { details: Review; key: string }) =>
      createCashOperation(
        details.kind,
        {
          account_id: details.account.id,
          amount: details.amount,
          description: details.description,
        },
        key,
      ),
    onSuccess: async (transaction, { details }) => {
      attempt.current = null;
      setDone({ kind: details.kind, transaction });
      setReview(null);
      setAccountNumber("");
      setAmount("");
      setDescription("");
      await queryClient.invalidateQueries({ queryKey: ["accounts"] });
      await queryClient.invalidateQueries({ queryKey: ["transactions"] });
      await queryClient.invalidateQueries({ queryKey: ["statement"] });
    },
  });

  function handleReview(event: FormEvent) {
    event.preventDefault();
    setFormError(null);
    setDone(null);
    operation.reset();

    const number = accountNumber.trim();
    const value = amount.trim();

    if (!ACCOUNT_NUMBER_PATTERN.test(number)) {
      setFormError("The account number has 12 digits.");
      return;
    }
    if (!AMOUNT_PATTERN.test(value) || !/[1-9]/.test(value)) {
      setFormError("Enter a valid amount, for example 25.50.");
      return;
    }

    lookup.mutate(number, {
      onSuccess: (account) =>
        setReview({ kind, account, amount: value, description: description.trim() }),
    });
  }

  function handleConfirm() {
    if (!review) {
      return;
    }
    const signature = JSON.stringify([
      review.kind,
      review.account.id,
      review.amount,
      review.description,
    ]);
    if (attempt.current?.signature !== signature) {
      attempt.current = { signature, key: crypto.randomUUID() };
    }
    operation.mutate({ details: review, key: attempt.current.key });
  }

  function handleBack() {
    operation.reset();
    setReview(null);
  }

  const label = (value: CashKind) => (value === "deposit" ? "Deposit" : "Withdrawal");

  if (review) {
    return (
      <div className="max-w-md space-y-4 rounded-xl bg-white p-6 shadow">
        <h2 className="text-lg font-semibold text-slate-800">Review the {label(review.kind).toLowerCase()}</h2>
        <dl className="space-y-2 text-sm">
          <div className="flex justify-between">
            <dt className="text-slate-500">Account</dt>
            <dd className="font-mono">{review.account.account_number}</dd>
          </div>
          <div className="flex justify-between">
            <dt className="text-slate-500">Amount</dt>
            <dd className="font-semibold">{formatMoney(review.amount)}</dd>
          </div>
          {review.description && (
            <div className="flex justify-between">
              <dt className="text-slate-500">Note</dt>
              <dd>{review.description}</dd>
            </div>
          )}
        </dl>

        {operation.isError && (
          <div role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">
            <p>{getErrorMessage(operation.error)}</p>
            <p className="mt-1 text-red-600">
              If you are not sure it went through, press the button again. The bank
              will not process it twice.
            </p>
          </div>
        )}

        <div className="flex gap-3">
          <button
            type="button"
            onClick={handleConfirm}
            disabled={operation.isPending}
            className="flex-1 rounded-lg bg-blue-600 px-4 py-2 font-medium text-white hover:bg-blue-700 disabled:opacity-60"
          >
            {operation.isPending
              ? "Processing..."
              : operation.isError
                ? "Try again"
                : `Confirm ${review.kind === "deposit" ? "deposit" : "withdrawal"}`}
          </button>
          <button
            type="button"
            onClick={handleBack}
            disabled={operation.isPending}
            className="rounded-lg border border-slate-300 px-4 py-2 text-slate-700 hover:bg-slate-100 disabled:opacity-60"
          >
            Back
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-md space-y-4">
      {done && (
        <p role="status" className="rounded-lg bg-green-50 px-3 py-2 text-sm text-green-800">
          {label(done.kind)} of {formatMoney(done.transaction.amount)} completed. Reference:{" "}
          <span className="font-mono">{done.transaction.id.slice(0, 8)}</span>
        </p>
      )}

      <form onSubmit={handleReview} className="space-y-4 rounded-xl bg-white p-6 shadow">
        <fieldset className="flex gap-4">
          <legend className="mb-1 block text-sm font-medium text-slate-700">Operation</legend>
          {(["deposit", "withdraw"] as const).map((value) => (
            <label key={value} className="flex items-center gap-2 text-sm">
              <input
                type="radio"
                name="kind"
                value={value}
                checked={kind === value}
                onChange={() => setKind(value)}
              />
              {value === "deposit" ? "Deposit" : "Withdrawal"}
            </label>
          ))}
        </fieldset>

        <div>
          <label htmlFor="account-number" className="block text-sm font-medium text-slate-700">
            Account number
          </label>
          <input
            id="account-number"
            inputMode="numeric"
            maxLength={12}
            autoComplete="off"
            required
            value={accountNumber}
            onChange={(e) => setAccountNumber(e.target.value)}
            className={`${inputClass} font-mono`}
          />
        </div>

        <div>
          <label htmlFor="cash-amount" className="block text-sm font-medium text-slate-700">
            Amount
          </label>
          <input
            id="cash-amount"
            inputMode="decimal"
            autoComplete="off"
            placeholder="0.00"
            required
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
            className={inputClass}
          />
        </div>

        <div>
          <label htmlFor="cash-note" className="block text-sm font-medium text-slate-700">
            Note (optional)
          </label>
          <input
            id="cash-note"
            maxLength={255}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            className={inputClass}
          />
        </div>

        {(formError || lookup.isError) && (
          <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">
            {formError ?? getErrorMessage(lookup.error)}
          </p>
        )}

        <button
          type="submit"
          disabled={lookup.isPending}
          className="w-full rounded-lg bg-blue-600 px-4 py-2 font-medium text-white hover:bg-blue-700 disabled:opacity-60"
        >
          {lookup.isPending ? "Checking account..." : "Review"}
        </button>
      </form>
    </div>
  );
}
