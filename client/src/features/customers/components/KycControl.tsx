import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { getErrorMessage } from "../../../lib/errors";
import { capitalize } from "../../../lib/format";
import { canVerifyKyc } from "../../../lib/permissions";
import { useAuth } from "../../auth/hooks";
import { setKycStatus } from "../api";
import type { Customer, KycStatus } from "../types";
import { KycBadge } from "./KycBadge";

// "submitted" is never chosen here: only the Submit button sets it.
const OPTIONS: KycStatus[] = ["verified", "rejected", "pending"];

export function KycControl({ customer }: { customer: Customer }) {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const [selected, setSelected] = useState<KycStatus | null>(null);
  const [note, setNote] = useState("");
  const value = selected ?? customer.kyc_status;
  const isDecision = value === "verified" || value === "rejected";

  const mutation = useMutation({
    mutationFn: () => setKycStatus(customer.id, value, note.trim() || undefined),
    onSuccess: async () => {
      setSelected(null);
      setNote("");
      await queryClient.invalidateQueries({ queryKey: ["customers"] });
    },
  });

  if (!user || !canVerifyKyc(user.role)) {
    return (
      <div className="space-y-1">
        <KycBadge status={customer.kyc_status} />
        {customer.kyc_status === "submitted" && (
          <p className="text-sm text-slate-600">Waiting for a manager to review.</p>
        )}
        {customer.kyc_status === "rejected" && customer.kyc_note && (
          <p className="text-sm text-red-700">Reason: {customer.kyc_note}</p>
        )}
      </div>
    );
  }

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center gap-3">
        <select
          aria-label="Identity (KYC) status"
          value={value}
          onChange={(e) => setSelected(e.target.value as KycStatus)}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
        >
          {customer.kyc_status === "submitted" && (
            <option value="submitted" disabled>
              Submitted (awaiting review)
            </option>
          )}
          {OPTIONS.map((status) => (
            <option key={status} value={status}>
              {capitalize(status)}
            </option>
          ))}
        </select>

        {isDecision && value !== customer.kyc_status && (
          <input
            aria-label="Note for the teller (optional)"
            placeholder="Note (optional)"
            maxLength={255}
            value={note}
            onChange={(e) => setNote(e.target.value)}
            className="min-w-48 flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
        )}

        <button
          type="button"
          disabled={value === customer.kyc_status || mutation.isPending}
          onClick={() => mutation.mutate()}
          className="rounded-lg bg-blue-600 px-3 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-60"
        >
          {mutation.isPending ? "Saving..." : "Save"}
        </button>
      </div>

      {customer.kyc_status === "rejected" && customer.kyc_note && (
        <p className="text-sm text-slate-600">Last note: {customer.kyc_note}</p>
      )}
      {mutation.isError && (
        <p role="alert" className="text-sm text-red-700">
          {getErrorMessage(mutation.error)}
        </p>
      )}
    </div>
  );
}
