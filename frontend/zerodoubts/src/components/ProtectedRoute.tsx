import { Navigate, Outlet, useLocation } from "react-router";

import { useAuth } from "../features/auth/hooks/authContext";

export function ProtectedRoute() {
  const { authenticated, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return <p className="muted page-loading">Validando sessão...</p>;
  }

  if (!authenticated) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  }

  return <Outlet />;
}
