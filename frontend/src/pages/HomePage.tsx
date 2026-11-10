import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import StatusCard from "../components/StatusCard";
import { fetchHealth } from "../services/health";
import type { HealthResponse } from "../types/api";

type LoadState =
  | { kind: "loading" }
  | { kind: "ready"; data: HealthResponse }
  | { kind: "error" };

export default function HomePage() {
  const [state, setState] = useState<LoadState>({ kind: "loading" });

  useEffect(() => {
    let cancelled = false;
    fetchHealth()
      .then((data) => {
        if (!cancelled) setState({ kind: "ready", data });
      })
      .catch(() => {
        if (!cancelled) setState({ kind: "error" });
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="mx-auto max-w-2xl space-y-4 p-6">
      <h1 className="text-2xl font-semibold text-slate-900">Restaurant Operations</h1>
      <p className="text-slate-700">
        Run your restaurant's menu, tables and kitchen from one place. Customers order from the QR code on each table.
      </p>
      <div className="flex flex-wrap gap-3">
        <Link className="rounded-md bg-slate-900 px-4 py-2 text-sm text-white" to="/login">Sign in</Link>
        <Link className="rounded-md border border-slate-300 px-4 py-2 text-sm" to="/register">Register your restaurant</Link>
      </div>
      <StatusCard title="System status">
        {state.kind === "loading" && <p className="text-sm">Checking…</p>}
        {state.kind === "error" && <p className="text-sm text-red-700">The server is not reachable.</p>}
        {state.kind === "ready" && (
          <p className="text-sm">
            API: <strong>{state.data.status}</strong>, database: <strong>{state.data.database}</strong>
          </p>
        )}
      </StatusCard>
    </div>
  );
}
