import type { RestaurantStatus } from "../types/api";

const labels: Record<RestaurantStatus, string> = {
  PENDING_APPROVAL: "Waiting for approval",
  ACTIVE: "Active",
  RESTRICTED: "Restricted",
  SUSPENDED: "Suspended",
  REJECTED: "Rejected",
};

const colours: Record<RestaurantStatus, string> = {
  PENDING_APPROVAL: "bg-slate-100 text-slate-700",
  ACTIVE: "bg-brand-soft text-brand-dark",
  RESTRICTED: "bg-amber-50 text-amber-900",
  SUSPENDED: "bg-slate-200 text-slate-800",
  REJECTED: "bg-red-50 text-red-800",
};

export default function StatusBadge({ status }: { status: RestaurantStatus }) {
  return (
    <span className={`inline-block rounded-full px-3 py-1 text-xs font-semibold ${colours[status]}`}>
      {labels[status]}
    </span>
  );
}
