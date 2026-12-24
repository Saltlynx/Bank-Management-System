import { useIdleTimeout } from "../../../hooks/useIdleTimeout";
import { useAuth } from "../../auth/hooks";

const IDLE_MS = 15 * 60 * 1000;
const WARN_MS = 60 * 1000;

export function IdleWarning() {
  const { logout } = useAuth();
  const { warning, remainingSeconds, stayActive } = useIdleTimeout({
    idleMs: IDLE_MS,
    warnMs: WARN_MS,
    onIdle: logout,
  });

  if (!warning) {
    return null;
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div
        role="alertdialog"
        aria-modal="true"
        aria-labelledby="idle-title"
        className="w-full max-w-sm rounded-xl bg-white p-6 shadow-lg"
      >
        <h2 id="idle-title" className="text-lg font-semibold text-slate-800">
          Are you still there?
        </h2>
        <p className="mt-2 text-sm text-slate-600">
          For your safety you will be signed out in {remainingSeconds} seconds.
        </p>
        <div className="mt-4 flex gap-3">
          <button
            type="button"
            onClick={stayActive}
            className="flex-1 rounded-lg bg-blue-600 px-4 py-2 font-medium text-white hover:bg-blue-700"
          >
            Stay signed in
          </button>
          <button
            type="button"
            onClick={logout}
            className="rounded-lg border border-slate-300 px-4 py-2 text-slate-700 hover:bg-slate-100"
          >
            Sign out
          </button>
        </div>
      </div>
    </div>
  );
}
