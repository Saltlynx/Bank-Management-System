import { useAuth } from "../../auth/hooks";

export default function DashboardPage() {
  const { user, logout } = useAuth();

  return (
    <main className="min-h-screen bg-slate-50 p-8">
      <div className="mx-auto max-w-2xl rounded-xl bg-white p-8 shadow">
        <h1 className="text-2xl font-bold text-slate-800">Welcome, {user?.full_name}</h1>
        <p className="mt-2 text-slate-600">
          Signed in as <span className="font-medium">{user?.email}</span> with the role{" "}
          <span className="rounded bg-blue-100 px-2 py-0.5 text-sm font-medium text-blue-800">
            {user?.role}
          </span>
        </p>
        <button
          type="button"
          onClick={logout}
          className="mt-6 rounded-lg border border-slate-300 px-4 py-2 text-slate-700 hover:bg-slate-100"
        >
          Sign out
        </button>
      </div>
    </main>
  );
}
