import type { RestaurantStatus } from "../types/api";

const labels: Record<RestaurantStatus, string> = {
  PENDING_APPROVAL: "Waiting for approval",
  ACTIVE: "Active",
  RESTRICTED: "Restricted",
  SUSPENDED: "Suspended",
  REJECTED: "Rejected",
};

const colours: Record<RestaurantStatus, string> = {
  PENDING_APPROVAL: "bg-amber-100 text-amber-900",
  ACTIVE: "bg-green-100 text-green-900",
  RESTRICTED: "bg-orange-100 text-orange-900",
  SUSPENDED: "bg-slate-200 text-slate-900",
  REJECTED: "bg-red-100 text-red-900",
};

export default function StatusBadge({ status }: { status: RestaurantStatus }) {
  return (
    <span className={`inline-block rounded-full px-3 py-1 text-xs font-semibold ${colours[status]}`}>
      {labels[status]}
    </span>
  );
}
