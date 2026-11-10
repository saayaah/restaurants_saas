import { Link } from "react-router-dom";
import StatusCard from "../../components/StatusCard";

export default function AdminDashboardPage() {
  return (
    <div className="max-w-3xl space-y-4">
      <h1 className="text-2xl font-semibold text-slate-900">Platform overview</h1>
      <StatusCard title="Available now">
        <ul className="list-inside list-disc space-y-2 text-sm">
          <li>
            <Link className="text-blue-700 underline" to="/admin/registrations">Restaurant registrations</Link>
          </li>
          <li>
            <Link className="text-blue-700 underline" to="/admin/support">Reconsideration requests</Link>
          </li>
        </ul>
      </StatusCard>
      <StatusCard title="Later phases">
        <p className="text-sm text-slate-600">
          Order monitoring, commission statements and payment verification are built in Phase 7.
        </p>
      </StatusCard>
    </div>
  );
}
