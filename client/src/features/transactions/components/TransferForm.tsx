import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useRef, useState, type FormEvent } from "react";

import { getErrorCode, getErrorMessage } from "../../../lib/errors";
import { formatMoney } from "../../../lib/format";
import { lookupAccount } from "../../accounts/api";
import { useAccounts } from "../../accounts/hooks";
import type { AccountLookup } from "../../accounts/types";
import { createTransfer, requestStepUp } from "../api";
import type { Transaction, TransferRequest } from "../types";

const AMOUNT_PATTERN = /^\d{1,16}(\.\d{1,2})?$/;
const ACCOUNT_NUMBER_PATTERN = /^\d{12}$/;

const inputClass =
  "mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 focus:border-blue-500 focus:outline-none";

interface Review {
  sourceId: string;
  sourceNumber: string;
  destination: AccountLookup;
  amount: string;
  description: string;
}

function toRequest(details: Review): TransferRequest {
  return {
    source_account_id: details.sourceId,
    destination_account_id: details.destination.id,
    amount: details.amount,
    description: details.description,
  };
}

export function TransferForm() {
  const queryClient = useQueryClient();
  const accounts = useAccounts(0);

  const [sourceId, setSourceId] = useState("");
  const [destinationNumber, setDestinationNumber] = useState("");
  const [amount, setAmount] = useState("");
  const [description, setDescription] = useState("");
  const [formError, setFormError] = useState<string | null>(null);
  const [review, setReview] = useState<Review | null>(null);
  const [done, setDone] = useState<Transaction | null>(null);
  const [stepUpCode, setStepUpCode] = useState("");

  // The same transfer always gets the same key, so a retry is safe.
  const attempt = useRef<{ signature: string; key: string } | null>(null);

  const sources = (accounts.data ?? []).filter((a) => a.status === "active");
  const selectedSourceId = sourceId || sources[0]?.id || "";

  const lookup = useMutation({ mutationFn: lookupAccount });

  const sendCode = useMutation({
    mutationFn: (details: Review) => requestStepUp(toRequest(details)),
  });

  const transfer = useMutation({
    mutationFn: ({
      details,
      key,
      code,
    }: {
      details: Review;
      key: string;
      code?: string;
    }) => createTransfer(toRequest(details), key, code),
    onSuccess: async (transaction) => {
      attempt.current = null;
      setStepUpCode("");
      sendCode.reset();
      setDone(transaction);
      setReview(null);
      setDestinationNumber("");
      setAmount("");
      setDescription("");

      await queryClient.invalidateQueries({ queryKey: ["accounts"] });
      await queryClient.invalidateQueries({ queryKey: ["transactions"] });
    },
  });

  const needsCode = getErrorCode(transfer.error) === "step_up_required";
  const showCode =
    needsCode || sendCode.isSuccess || sendCode.isError || stepUpCode !== "";

  function handleReview(event: FormEvent) {
    event.preventDefault();
    setFormError(null);
    setDone(null);
    setStepUpCode("");
    sendCode.reset();
    transfer.reset();

    const source = sources.find((a) => a.id === selectedSourceId);
    const number = destinationNumber.trim();
    const value = amount.trim();

    if (!source) {
      setFormError("Choose an account to send from.");
      return;
    }

    if (!ACCOUNT_NUMBER_PATTERN.test(number)) {
      setFormError("The destination account number has 12 digits.");
      return;
    }

    if (number === source.account_number) {
      setFormError("Choose a different destination account.");
      return;
    }

    if (!AMOUNT_PATTERN.test(value) || !/[1-9]/.test(value)) {
      setFormError("Enter a valid amount, for example 25.50.");
      return;
    }

    lookup.mutate(number, {
      onSuccess: (destination) =>
        setReview({
          sourceId: source.id,
          sourceNumber: source.account_number,
          destination,
          amount: value,
          description: description.trim(),
        }),
    });
  }

  function handleConfirm() {
    if (!review) {
      return;
    }

    const signature = JSON.stringify([
      review.sourceId,
      review.destination.id,
      review.amount,
      review.description,
    ]);

    if (attempt.current?.signature !== signature) {
      attempt.current = { signature, key: crypto.randomUUID() };
    }

    transfer.mutate({
      details: review,
      key: attempt.current.key,
      code: stepUpCode.trim() || undefined,
    });
  }

  function handleBack() {
    transfer.reset();
    sendCode.reset();
    setStepUpCode("");
    setReview(null);
  }

  if (accounts.isPending) {
    return <p className="text-slate-600">Loading your accounts...</p>;
  }

  if (review) {
    return (
      <div className="max-w-md space-y-4 rounded-xl bg-white p-6 shadow">
        <h2 className="text-lg font-semibold text-slate-800">
          Review your transfer
        </h2>

        <dl className="space-y-2 text-sm">
          <div className="flex justify-between">
            <dt className="text-slate-500">From</dt>
            <dd className="font-mono">{review.sourceNumber}</dd>
          </div>

          <div className="flex justify-between">
            <dt className="text-slate-500">To</dt>
            <dd className="font-mono">
              {review.destination.account_number}
            </dd>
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

        {transfer.isError && !needsCode && (
          <div
            role="alert"
            className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700"
          >
            <p>{getErrorMessage(transfer.error)}</p>
            <p className="mt-1 text-red-600">
              If you are not sure it went through, press the button again. The
              bank will not send the money twice.
            </p>
          </div>
        )}

        {showCode && (
          <div className="space-y-2 rounded-lg bg-amber-50 p-3 text-sm text-amber-900">
            <p>
              This amount needs a confirmation code. We email it to you.
            </p>

            <button
              type="button"
              disabled={sendCode.isPending}
              onClick={() => sendCode.mutate(review)}
              className="rounded-lg border border-amber-700 px-3 py-1.5 text-sm hover:bg-amber-100 disabled:opacity-60"
            >
              {sendCode.isPending ? "Sending..." : "Email me a code"}
            </button>

            {sendCode.isSuccess && (
              <p role="status">{sendCode.data}</p>
            )}

            {sendCode.isError && (
              <p role="alert" className="text-red-700">
                {getErrorMessage(sendCode.error)}
              </p>
            )}

            <input
              aria-label="Confirmation code"
              inputMode="numeric"
              autoComplete="one-time-code"
              maxLength={6}
              placeholder="6-digit code"
              value={stepUpCode}
              onChange={(e) => setStepUpCode(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 font-mono tracking-widest"
            />

            {transfer.isError && !needsCode && (
              <p role="alert" className="text-red-700">
                {getErrorMessage(transfer.error)}
              </p>
            )}
          </div>
        )}

        <div className="flex gap-3">
          <button
            type="button"
            onClick={handleConfirm}
            disabled={transfer.isPending}
            className="flex-1 rounded-lg bg-blue-600 px-4 py-2 font-medium text-white hover:bg-blue-700 disabled:opacity-60"
          >
            {transfer.isPending
              ? "Sending..."
              : transfer.isError
                ? "Try again"
                : "Confirm transfer"}
          </button>

          <button
            type="button"
            onClick={handleBack}
            disabled={transfer.isPending}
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
        <p
          role="status"
          className="rounded-lg bg-green-50 px-3 py-2 text-sm text-green-800"
        >
          Transfer of {formatMoney(done.amount)} completed. Reference:{" "}
          <span className="font-mono">{done.id.slice(0, 8)}</span>
        </p>
      )}

      {sources.length === 0 ? (
        <p className="rounded-xl bg-white p-6 text-slate-600 shadow">
          There is no active account to send money from.
        </p>
      ) : (
        <form
          onSubmit={handleReview}
          className="space-y-4 rounded-xl bg-white p-6 shadow"
        >
          <div>
            <label
              htmlFor="source"
              className="block text-sm font-medium text-slate-700"
            >
              From account
            </label>

            <select
              id="source"
              value={selectedSourceId}
              onChange={(e) => setSourceId(e.target.value)}
              className={inputClass}
            >
              {sources.map((account) => (
                <option key={account.id} value={account.id}>
                  {account.account_number} ({formatMoney(account.balance)})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label
              htmlFor="destination"
              className="block text-sm font-medium text-slate-700"
            >
              To account number
            </label>

            <input
              id="destination"
              inputMode="numeric"
              maxLength={12}
              autoComplete="off"
              required
              value={destinationNumber}
              onChange={(e) => setDestinationNumber(e.target.value)}
              className={`${inputClass} font-mono`}
            />
          </div>

          <div>
            <label
              htmlFor="amount"
              className="block text-sm font-medium text-slate-700"
            >
              Amount
            </label>

            <input
              id="amount"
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
            <label
              htmlFor="description"
              className="block text-sm font-medium text-slate-700"
            >
              Note (optional)
            </label>

            <input
              id="description"
              maxLength={255}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className={inputClass}
            />
          </div>

          {(formError || lookup.isError) && (
            <p
              role="alert"
              className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700"
            >
              {formError ?? getErrorMessage(lookup.error)}
            </p>
          )}

          <button
            type="submit"
            disabled={lookup.isPending}
            className="w-full rounded-lg bg-blue-600 px-4 py-2 font-medium text-white hover:bg-blue-700 disabled:opacity-60"
          >
            {lookup.isPending ? "Checking account..." : "Review transfer"}
          </button>
        </form>
      )}
    </div>
  );
}

