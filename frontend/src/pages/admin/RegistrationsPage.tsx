import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import StatusBadge from "../../components/StatusBadge";
import { ErrorBanner, Field } from "../../components/Form";
import { adminApi } from "../../services/admin";
import { errorMessage } from "../../services/errors";
import type { AdminRegistrationSummary, RestaurantStatus } from "../../types/api";

const FILTERS: (RestaurantStatus | "")[] = ["", "PENDING_APPROVAL", "ACTIVE", "REJECTED", "SUSPENDED"];

export default function RegistrationsPage() {
  const [items, setItems] = useState<AdminRegistrationSummary[]>([]);
  const [filter, setFilter] = useState<RestaurantStatus | "">("PENDING_APPROVAL");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    adminApi
      .registrations(filter || undefined)
      .then(setItems)
      .catch((err) => setError(errorMessage(err)));
  }, [filter]);

  return (
    <div className="max-w-4xl space-y-4">
      <h1 className="text-2xl font-semibold text-slate-900">Restaurant registrations</h1>
      <ErrorBanner message={error} />
      <Field label="Show">
        <select
          className="rounded-md border border-slate-300 bg-white px-3 py-2"
          value={filter}
          onChange={(e) => setFilter(e.target.value as RestaurantStatus | "")}
        >
          {FILTERS.map((f) => (
            <option key={f || "all"} value={f}>
              {f ? f.replace("_", " ").toLowerCase() : "all restaurants"}
            </option>
          ))}
        </select>
      </Field>
      {items.length === 0 && !error && <p className="text-sm text-slate-600">Nothing to show.</p>}
      <ul className="divide-y divide-slate-200 rounded-lg border border-slate-200 bg-white">
        {items.map((r) => (
          <li key={r.id} className="flex flex-wrap items-center justify-between gap-3 p-4">
            <div>
              <Link className="font-medium text-blue-700 underline" to={`/admin/registrations/${r.id}`}>
                {r.name}
              </Link>
              <div className="text-sm text-slate-600">
                Owner: {r.owner.phone} · {r.owner.email}
              </div>
            </div>
            <StatusBadge status={r.status} />
          </li>
        ))}
      </ul>
    </div>
  );
}
