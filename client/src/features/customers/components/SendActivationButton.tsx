import { useMutation } from "@tanstack/react-query";

import { getErrorMessage } from "../../../lib/errors";
import { sendActivation } from "../api";
import type { Customer } from "../types";

export function SendActivationButton({ customer }: { customer: Customer }) {
  const mutation = useMutation({ mutationFn: () => sendActivation(customer.id) });

  if (customer.kyc_status !== "verified") {
    return null;
  }
  if (!customer.email) {
    return (
      <p className="text-sm text-slate-600">
        Add an email to this customer to offer online banking.
      </p>
    );
  }

  return (
    <div className="space-y-2">
      <button
        type="button"
        disabled={mutation.isPending}
        onClick={() => mutation.mutate()}
        className="rounded-lg border border-blue-600 px-4 py-2 text-sm font-medium text-blue-700 hover:bg-blue-50 disabled:opacity-60"
      >
        {mutation.isPending
          ? "Sending..."
          : customer.user_id
            ? "Send a new activation code"
            : "Send activation code"}
      </button>
      {mutation.isSuccess && (
        <p role="status" className="text-sm text-green-700">
          {mutation.data}
        </p>
      )}
      {mutation.isError && (
        <p role="alert" className="text-sm text-red-700">
          {getErrorMessage(mutation.error)}
        </p>
      )}
    </div>
  );
}
