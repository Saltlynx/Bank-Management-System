import { NotificationBell } from "../../features/notifications/components/NotificationBell";
import { useAuth } from "../../features/auth/hooks";
import { Badge } from "../ui/Badge";

export function Navbar() {
  const { user, logout } = useAuth();

  return (
    <header className="flex items-center justify-between border-b border-slate-200 bg-white px-4 py-3">
      <span className="font-bold text-slate-800">Bank Management System</span>
      <div className="flex items-center gap-3">
        <span className="hidden text-sm text-slate-600 sm:inline">{user?.full_name}</span>
        {user && <Badge tone="blue">{user.role}</Badge>}
        <NotificationBell />
        <button
          type="button"
          onClick={logout}
          className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm text-slate-700 hover:bg-slate-100"
        >
          Sign out
        </button>
      </div>
    </header>
  );
}
