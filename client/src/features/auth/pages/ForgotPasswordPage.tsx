import { useMutation } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";

import { getErrorMessage } from "../../../lib/errors";
import { forgotPassword } from "../api";

export default function ForgotPasswordPage() {
  const navigate = useNavigate();
  const [email, setEmail] = useState("");

  const mutation = useMutation({
    mutationFn: forgotPassword,
    onSuccess: (_data, sentTo) =>
      navigate(`/reset-password?email=${encodeURIComponent(sentTo)}`),
  });

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    mutation.mutate(email.trim());
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-slate-50 p-4">
      <div className="w-full max-w-sm rounded-xl bg-white p-8 shadow">
        <h1 className="text-2xl font-bold text-slate-800">Forgot your password?</h1>
        <p className="mb-6 mt-1 text-sm text-slate-500">
          Enter your email. If it is registered, we send you a 6-digit code.
        </p>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label htmlFor="email" className="block text-sm font-medium text-slate-700">
              Email
            </label>
            <input
              id="email"
              type="email"
              autoComplete="username"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 focus:border-blue-500 focus:outline-none"
            />
          </div>

          {mutation.isError && (
            <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">
              {getErrorMessage(mutation.error)}
            </p>
          )}

          <button
            type="submit"
            disabled={mutation.isPending}
            className="w-full rounded-lg bg-blue-600 px-4 py-2 font-medium text-white hover:bg-blue-700 disabled:opacity-60"
          >
            {mutation.isPending ? "Sending..." : "Send code"}
          </button>
        </form>

        <Link to="/login" className="mt-4 block text-center text-sm text-blue-600 hover:underline">
          Back to sign in
        </Link>
      </div>
    </main>
  );
}
