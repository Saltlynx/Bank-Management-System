import { NavLink } from "react-router-dom";

import { useAuth } from "../../features/auth/hooks";
import { canViewAllAccounts } from "../../lib/permissions";

export function Sidebar() {
  const { user } = useAuth();
  if (!user) {
    return null;
  }

  const links = [
    { to: "/", label: "Dashboard", end: true },
    {
      to: "/accounts",
      label: canViewAllAccounts(user.role) ? "Accounts" : "My accounts",
      end: false,
    },
    { to: "/transfer", label: "Transfer", end: false },
    { to: "/transactions", label: "Transactions", end: false },
  ];

  return (
    <nav className="flex gap-1 border-b border-slate-200 bg-white p-2 md:w-56 md:flex-col md:border-b-0 md:border-r md:p-4">
      {links.map((link) => (
        <NavLink
          key={link.to}
          to={link.to}
          end={link.end}
          className={({ isActive }) =>
            `rounded-lg px-3 py-2 text-sm font-medium ${
              isActive
                ? "bg-blue-50 text-blue-700"
                : "text-slate-600 hover:bg-slate-100"
            }`
          }
        >
          {link.label}
        </NavLink>
      ))}
    </nav>
  );
}
