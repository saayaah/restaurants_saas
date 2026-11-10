import type { ReactNode } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../app/AuthContext";

/** Kitchen staff see only the order screen (D-024), so the layout has no navigation. */
export default function KitchenLayout({ children }: { children: ReactNode }) {
  const { signOut } = useAuth();
  const navigate = useNavigate();

  return (
    <div className="min-h-screen bg-slate-900 text-white">
      <header className="flex items-center justify-between border-b border-slate-700 px-4 py-3">
        <span className="text-lg font-semibold">Kitchen</span>
        <button
          type="button"
          className="rounded-md border border-slate-600 px-3 py-1 text-sm"
          onClick={() => {
            signOut();
            navigate("/login", { replace: true });
          }}
        >
          Sign out
        </button>
      </header>
      <main className="p-4">{children}</main>
    </div>
  );
}
