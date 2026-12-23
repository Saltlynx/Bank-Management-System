import { Navigate, Outlet, useLocation } from "react-router-dom";

import { useAuth } from "../hooks";

export function ProtectedRoute() {
  const { status } = useAuth();
  const location = useLocation();

  if (status === "loading") {
    return <p className="p-8 text-slate-600">Loading...</p>;
  }
  if (status === "unauthenticated") {
    return <Navigate to="/login" replace state={{ from: location }} />;
  }
  return <Outlet />;
}
