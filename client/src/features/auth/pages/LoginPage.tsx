import { Navigate, useLocation } from "react-router-dom";

import { LoginForm } from "../components/LoginForm";
import { useAuth } from "../hooks";

export default function LoginPage() {
  const { status } = useAuth();
  const location = useLocation();
  const from =
    (location.state as { from?: { pathname: string } } | null)?.from?.pathname ?? "/";

  if (status === "authenticated") {
    return <Navigate to={from} replace />;
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-slate-50 p-4">
      <div className="w-full max-w-sm rounded-xl bg-white p-8 shadow">
        <h1 className="text-2xl font-bold text-slate-800">Bank Management System</h1>
        <p className="mb-6 mt-1 text-sm text-slate-500">Sign in to continue</p>
        <LoginForm />
      </div>
    </main>
  );
}
