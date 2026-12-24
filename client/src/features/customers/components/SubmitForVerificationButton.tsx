import { useMutation, useQueryClient } from "@tanstack/react-query";

import { getErrorMessage } from "../../../lib/errors";
import { canVerifyKyc } from "../../../lib/permissions";
import { useAuth } from "../../auth/hooks";
import { submitKyc } from "../api";
import type { Customer } from "../types";

// For tellers. Reviewers decide directly, so they do not need it.
export function SubmitForVerificationButton({ customer }: { customer: Customer }) {
  const { user } = useAuth();
  const queryClient = useQueryClient();

  const mutation = useMutation({
    mutationFn: () => submitKyc(customer.id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["customers"] }),
  });

  const canSubmit = customer.kyc_status === "pending" || customer.kyc_status === "rejected";
  if (!user || canVerifyKyc(user.role) || !canSubmit) {
    return null;
  }

  return (
    <div className="mt-3 space-y-2">
      <button
        type="button"
        disabled={mutation.isPending}
        onClick={() => mutation.mutate()}
        className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-60"
      >
        {mutation.isPending
          ? "Submitting..."
          : customer.kyc_status === "rejected"
            ? "Submit again for verification"
            : "Submit for verification"}
      </button>
      {mutation.isError && (
        <p role="alert" className="text-sm text-red-700">
          {getErrorMessage(mutation.error)}
        </p>
      )}
    </div>
  );
}
