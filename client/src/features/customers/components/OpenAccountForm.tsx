import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { capitalize } from "../../../lib/format";
import { getErrorMessage } from "../../../lib/errors";
import { openAccount } from "../../accounts/api";
import type { AccountType } from "../../accounts/types";

const TYPES: AccountType[] = ["savings", "checking"];

export function OpenAccountForm({
  customerId,
  verified,
}: {
  customerId: string;
  verified: boolean;
}) {
  const queryClient = useQueryClient();
  const [accountType, setAccountType] = useState<AccountType>("savings");

  const mutation = useMutation({
    mutationFn: () => openAccount(customerId, accountType),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["customer-accounts", customerId] });
      await queryClient.invalidateQueries({ queryKey: ["accounts"] });
    },
  });

  if (!verified) {
    return (
      <p className="rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-800">
        The customer's identity must be verified before an account can be opened.
      </p>
    );
  }

  return (
    <div className="space-y-2">
      <div className="flex items-center gap-3">
        <select
          aria-label="Account type"
          value={accountType}
          onChange={(e) => setAccountType(e.target.value as AccountType)}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
        >
          {TYPES.map((type) => (
            <option key={type} value={type}>
              {capitalize(type)}
            </option>
          ))}
        </select>
        <button
          type="button"
          disabled={mutation.isPending}
          onClick={() => mutation.mutate()}
          className="rounded-lg bg-blue-600 px-3 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-60"
        >
          {mutation.isPending ? "Opening..." : "Open account"}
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
