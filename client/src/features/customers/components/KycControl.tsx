import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { capitalize } from "../../../lib/format";
import { getErrorMessage } from "../../../lib/errors";
import { canVerifyKyc } from "../../../lib/permissions";
import { useAuth } from "../../auth/hooks";
import { setKycStatus } from "../api";
import type { Customer, KycStatus } from "../types";
import { KycBadge } from "./KycBadge";

const STATUSES: KycStatus[] = ["pending", "verified", "rejected"];

export function KycControl({ customer }: { customer: Customer }) {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const [selected, setSelected] = useState<KycStatus | null>(null);
  const value = selected ?? customer.kyc_status;

  const mutation = useMutation({
    mutationFn: (status: KycStatus) => setKycStatus(customer.id, status),
    onSuccess: async () => {
      setSelected(null);
      await queryClient.invalidateQueries({ queryKey: ["customers"] });
    },
  });

  if (!user || !canVerifyKyc(user.role)) {
    return (
      <div className="flex items-center gap-2">
        <KycBadge status={customer.kyc_status} />
        <span className="text-xs text-slate-500">Only a manager can change this.</span>
      </div>
    );
  }

  return (
    <div className="space-y-2">
      <div className="flex items-center gap-3">
        <select
          aria-label="Identity (KYC) status"
          value={value}
          onChange={(e) => setSelected(e.target.value as KycStatus)}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
        >
          {STATUSES.map((status) => (
            <option key={status} value={status}>
              {capitalize(status)}
            </option>
          ))}
        </select>
        <button
          type="button"
          disabled={value === customer.kyc_status || mutation.isPending}
          onClick={() => mutation.mutate(value)}
          className="rounded-lg bg-blue-600 px-3 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-60"
        >
          {mutation.isPending ? "Saving..." : "Save"}
        </button>
      </div>
      {mutation.isError && (
        <p role="alert" className="text-sm text-red-700">
          {getErrorMessage(mutation.error)}
        </p>
      )}
    </div>
  );
}
