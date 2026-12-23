import { useMutation } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";

import { getErrorMessage } from "../../../lib/errors";
import { isPasswordAcceptable } from "../../../lib/password";
import { PasswordStrengthMeter } from "../../auth/components/PasswordStrengthMeter";
import { changePassword } from "../api";

const inputClass =
  "mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 focus:border-blue-500 focus:outline-none";

export function ChangePasswordForm() {
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [confirm, setConfirm] = useState("");
  const [formError, setFormError] = useState<string | null>(null);
  const [done, setDone] = useState(false);

  const mutation = useMutation({
    mutationFn: changePassword,
    onSuccess: () => {
      setCurrent("");
      setNext("");
      setConfirm("");
      setDone(true);
    },
  });

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setDone(false);
    mutation.reset();

    if (!isPasswordAcceptable(next)) {
      setFormError("The new password does not meet the rules below.");
    } else if (next === current) {
      setFormError("The new password must be different from the current one.");
    } else if (next !== confirm) {
      setFormError("The two new passwords do not match.");
    } else {
      setFormError(null);
      mutation.mutate({ current_password: current, new_password: next });
    }
  }

  return (
    <form onSubmit={handleSubmit} className="max-w-md space-y-4 rounded-xl bg-white p-6 shadow">
      <h2 className="text-lg font-semibold text-slate-800">Change password</h2>

      <div>
        <label htmlFor="current" className="block text-sm font-medium text-slate-700">
          Current password
        </label>
        <input
          id="current"
          type="password"
          autoComplete="current-password"
          required
          value={current}
          onChange={(e) => setCurrent(e.target.value)}
          className={inputClass}
        />
      </div>

      <div>
        <label htmlFor="new-password" className="block text-sm font-medium text-slate-700">
          New password
        </label>
        <input
          id="new-password"
          type="password"
          autoComplete="new-password"
          required
          value={next}
          onChange={(e) => setNext(e.target.value)}
          className={inputClass}
        />
        <PasswordStrengthMeter password={next} />
      </div>

      <div>
        <label htmlFor="confirm" className="block text-sm font-medium text-slate-700">
          Repeat the new password
        </label>
        <input
          id="confirm"
          type="password"
          autoComplete="new-password"
          required
          value={confirm}
          onChange={(e) => setConfirm(e.target.value)}
          className={inputClass}
        />
      </div>

      {(formError || mutation.isError) && (
        <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">
          {formError ?? getErrorMessage(mutation.error)}
        </p>
      )}
      {done && (
        <p role="status" className="rounded-lg bg-green-50 px-3 py-2 text-sm text-green-800">
          Your password was changed.
        </p>
      )}

      <button
        type="submit"
        disabled={mutation.isPending}
        className="w-full rounded-lg bg-blue-600 px-4 py-2 font-medium text-white hover:bg-blue-700 disabled:opacity-60"
      >
        {mutation.isPending ? "Saving..." : "Change password"}
      </button>
    </form>
  );
}
