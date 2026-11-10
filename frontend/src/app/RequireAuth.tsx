import type { ReactNode } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "./AuthContext";
import type { Me } from "../types/api";

interface RequireAuthProps {
  allow: (me: Me) => boolean;
  children: ReactNode;
}

/**
 * Route guard for screens. It is a usability layer only: every API call is still
 * checked by the backend permissions.
 */
export default function RequireAuth({ allow, children }: RequireAuthProps) {
  const { me, loading } = useAuth();
  const location = useLocation();

  if (loading) return <p className="p-8 text-slate-600">Loading…</p>;
  if (!me) return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  if (!allow(me)) return <Navigate to="/" replace />;
  return <>{children}</>;
}

export const isAdmin = (me: Me) => me.is_platform_admin;
export const isOwner = (me: Me) => me.memberships.some((m) => m.role === "OWNER");
export const isKitchen = (me: Me) => me.memberships.some((m) => m.role === "KITCHEN");
