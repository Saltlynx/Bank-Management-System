import { useMutation } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { getErrorMessage } from "../../../lib/errors";
import { isPasswordAcceptable } from "../../../lib/password";
import { activateAccount } from "../api";
import { PasswordStrengthMeter } from "../components/PasswordStrengthMeter";

const inputClass =
  "mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 focus:border-blue-500 focus:outline-none";

export default function ActivatePage() {
  const [params] = useSearchParams();

  const [email, setEmail] = useState(params.get("email") ?? "");
  const [code, setCode] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [formError, setFormError] = useState<string | null>(null);

  const mutation = useMutation({
    mutationFn: activateAccount,
  });

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!/^\d{6}$/.test(code.trim())) {
      setFormError("Enter the 6-digit code from the email.");
      return;
    }

    if (!isPasswordAcceptable(password)) {
      setFormError("The password does not meet the rules below.");
      return;
    }

    if (password !== confirm) {
      setFormError("The two passwords do not match.");
      return;
    }

    setFormError(null);

    mutation.mutate({
      email: email.trim(),
      code: code.trim(),
      password,
    });
  }

  if (mutation.isSuccess) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-slate-50 p-4">
        <div className="w-full max-w-sm rounded-xl bg-white p-8 text-center shadow">
          <h1 className="text-2xl font-bold text-slate-800">
            You are all set
          </h1>

          <p className="mt-2 text-sm text-slate-600">
            Your online banking is active. Sign in with your email and new
            password.
          </p>

          <Link
            to="/login"
            className="mt-6 inline-block rounded-lg bg-blue-600 px-4 py-2 font-medium text-white hover:bg-blue-700"
          >
            Go to sign in
          </Link>
        </div>
      </main>
    );
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-slate-50 p-4">
      <div className="w-full max-w-sm rounded-xl bg-white p-8 shadow">
        <h1 className="text-2xl font-bold text-slate-800">
          Activate online banking
        </h1>

        <p className="mb-6 mt-1 text-sm text-slate-500">
          Enter the code your bank emailed you, and choose your own password.
        </p>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label
              htmlFor="email"
              className="block text-sm font-medium text-slate-700"
            >
              Email
            </label>

            <input
              id="email"
              type="email"
              autoComplete="username"
              required
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              className={inputClass}
            />
          </div>

          <div>
            <label
              htmlFor="code"
              className="block text-sm font-medium text-slate-700"
            >
              6-digit code
            </label>

            <input
              id="code"
              inputMode="numeric"
              autoComplete="one-time-code"
              maxLength={6}
              required
              value={code}
              onChange={(event) =>
                setCode(event.target.value.replace(/\D/g, "").slice(0, 6))
              }
              className={`${inputClass} font-mono tracking-widest`}
            />
          </div>

          <div>
            <label
              htmlFor="password"
              className="block text-sm font-medium text-slate-700"
            >
              Choose a password
            </label>

            <input
              id="password"
              type="password"
              autoComplete="new-password"
              required
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              className={inputClass}
            />

            <PasswordStrengthMeter password={password} />
          </div>

          <div>
            <label
              htmlFor="confirm"
              className="block text-sm font-medium text-slate-700"
            >
              Repeat the password
            </label>

            <input
              id="confirm"
              type="password"
              autoComplete="new-password"
              required
              value={confirm}
              onChange={(event) => setConfirm(event.target.value)}
              className={inputClass}
            />
          </div>

          {(formError || mutation.isError) && (
            <p
              role="alert"
              className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700"
            >
              {formError ?? getErrorMessage(mutation.error)}
            </p>
          )}

          <button
            type="submit"
            disabled={mutation.isPending}
            className="w-full rounded-lg bg-blue-600 px-4 py-2 font-medium text-white hover:bg-blue-700 disabled:opacity-60"
          >
            {mutation.isPending ? "Activating..." : "Activate"}
          </button>
        </form>
      </div>
    </main>
  );
}

