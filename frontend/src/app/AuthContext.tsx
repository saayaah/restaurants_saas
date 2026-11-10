import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { authApi } from "../services/auth";
import { tokenStore } from "../services/tokens";
import type { Me } from "../types/api";

interface AuthValue {
  me: Me | null;
  loading: boolean;
  signIn: (phone: string, password: string) => Promise<Me>;
  signOut: () => void;
  reload: () => Promise<void>;
}

const AuthContext = createContext<AuthValue | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [me, setMe] = useState<Me | null>(null);
  const [loading, setLoading] = useState(true);

  const reload = useCallback(async () => {
    if (!tokenStore.getAccess() && !tokenStore.getRefresh()) {
      setMe(null);
      return;
    }
    try {
      setMe(await authApi.me());
    } catch {
      tokenStore.clear();
      setMe(null);
    }
  }, []);

  useEffect(() => {
    reload().finally(() => setLoading(false));
  }, [reload]);

  const signIn = useCallback(
    async (phone: string, password: string): Promise<Me> => {
      const tokens = await authApi.login(phone, password);
      tokenStore.set(tokens.access, tokens.refresh);
      const current = await authApi.me();
      setMe(current);
      return current;
    },
    [],
  );

  const signOut = useCallback(() => {
    tokenStore.clear();
    setMe(null);
  }, []);

  const value = useMemo(() => ({ me, loading, signIn, signOut, reload }), [me, loading, signIn, signOut, reload]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthValue {
  const value = useContext(AuthContext);
  if (!value) throw new Error("useAuth must be used inside AuthProvider");
  return value;
}

/** Where each kind of user lands after signing in. */
export function homeFor(me: Me): string {
  if (me.is_platform_admin) return "/admin";
  if (me.memberships.some((m) => m.role === "OWNER")) return "/owner";
  if (me.memberships.some((m) => m.role === "KITCHEN")) return "/kitchen";
  return "/";
}
