import { useEffect, useState } from "react";
import { Navigate, useParams } from "react-router-dom";
import { customerApi } from "../../services/customer";
import { errorMessage } from "../../services/errors";
import { ErrorBanner } from "../../components/Form";
import { CustomerShell } from "./MenuPage";

/** A guest scans the code on their table. The table is known, so they go straight to the menu. */
export default function TableEntryPage() {
  const { token = "" } = useParams();
  const [target, setTarget] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    customerApi
      .tableEntry(token)
      .then((data) => setTarget(`/r/${data.menu_token}?t=${encodeURIComponent(data.table_token)}`))
      .catch((err) => setError(errorMessage(err)));
  }, [token]);

  if (target) return <Navigate to={target} replace />;
  return (
    <CustomerShell>
      <ErrorBanner message={error} />
      {!error && <p className="text-slate-600">Opening the menu…</p>}
    </CustomerShell>
  );
}
