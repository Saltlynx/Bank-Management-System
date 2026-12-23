import { Navigate, Outlet } from "react-router-dom";

import { isStaff } from "../../../lib/permissions";
import { useAuth } from "../hooks";

// Only a convenience: the backend enforces the real permission.
export function StaffRoute() {
  const { user } = useAuth();

  if (!user || !isStaff(user.role)) {
    return <Navigate to="/" replace />;
  }
  return <Outlet />;
}
