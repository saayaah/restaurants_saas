import { useParams } from "react-router-dom";
import CustomerLayout from "../../layouts/CustomerLayout";
import PhasePlaceholder from "../../components/PhasePlaceholder";

export default function MenuPage() {
  const { token } = useParams();
  return (
    <CustomerLayout>
      <PhasePlaceholder
        title="Restaurant menu"
        phase="Phase 4"
        description={`The public menu for QR token ${token ? "received" : "missing"} will load here once the customer app is built.`}
      />
    </CustomerLayout>
  );
}
