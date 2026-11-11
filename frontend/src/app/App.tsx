import type { ReactNode } from "react";
import { Route, Routes } from "react-router-dom";
import HomePage from "../pages/HomePage";
import NotFoundPage from "../pages/NotFoundPage";
import LoginPage from "../pages/auth/LoginPage";
import RegisterPage from "../pages/auth/RegisterPage";
import StaffActivatePage from "../pages/auth/StaffActivatePage";
import MenuPage from "../pages/customer/MenuPage";
import CartPage from "../pages/customer/CartPage";
import SessionPage from "../pages/customer/SessionPage";
import SessionsPage from "../pages/restaurant/SessionsPage";
import OwnerDashboardPage from "../pages/restaurant/OwnerDashboardPage";
import StaffPage from "../pages/restaurant/StaffPage";
import SettingsPage from "../pages/restaurant/SettingsPage";
import OwnerMenuPage from "../pages/restaurant/OwnerMenuPage";
import TablesPage from "../pages/restaurant/TablesPage";
import KitchenPage from "../pages/kitchen/KitchenPage";
import AdminDashboardPage from "../pages/admin/AdminDashboardPage";
import RegistrationsPage from "../pages/admin/RegistrationsPage";
import RegistrationDetailPage from "../pages/admin/RegistrationDetailPage";
import SupportRequestsPage from "../pages/admin/SupportRequestsPage";
import DashboardLayout from "../layouts/DashboardLayout";
import KitchenLayout from "../layouts/KitchenLayout";
import RequireAuth, { isAdmin, isKitchen, isOwner } from "./RequireAuth";

const ownerNav = [
  { to: "/owner", label: "Overview" },
  { to: "/owner/settings", label: "Profile & settings" },
  { to: "/owner/menu", label: "Menu" },
  { to: "/owner/tables", label: "Tables & QR" },
  { to: "/owner/sessions", label: "Guest sessions" },
  { to: "/kitchen", label: "Kitchen screen" },
  { to: "/owner/staff", label: "Kitchen staff" },
];

const adminNav = [
  { to: "/admin", label: "Overview" },
  { to: "/admin/registrations", label: "Registrations" },
  { to: "/admin/support", label: "Reconsideration" },
];

function ownerPage(element: ReactNode) {
  return (
    <RequireAuth allow={isOwner}>
      <DashboardLayout title="Owner" navItems={ownerNav}>{element}</DashboardLayout>
    </RequireAuth>
  );
}

function adminPage(element: ReactNode) {
  return (
    <RequireAuth allow={isAdmin}>
      <DashboardLayout title="Super Admin" navItems={adminNav}>{element}</DashboardLayout>
    </RequireAuth>
  );
}

/**
 * Route map. The backend is the security boundary; these guards only decide
 * which screens a signed-in user is shown.
 */
export default function App() {
  return (
    <Routes>
      <Route path="/" element={<HomePage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/staff/activate" element={<StaffActivatePage />} />
      <Route path="/r/:token" element={<MenuPage />} />
      <Route path="/r/:token/cart" element={<CartPage />} />
      <Route path="/r/:token/session" element={<SessionPage />} />

      <Route path="/owner" element={ownerPage(<OwnerDashboardPage />)} />
      <Route path="/owner/settings" element={ownerPage(<SettingsPage />)} />
      <Route path="/owner/menu" element={ownerPage(<OwnerMenuPage />)} />
      <Route path="/owner/tables" element={ownerPage(<TablesPage />)} />
      <Route path="/owner/sessions" element={ownerPage(<SessionsPage />)} />
      <Route path="/owner/staff" element={ownerPage(<StaffPage />)} />

      <Route
        path="/kitchen"
        element={
          <RequireAuth allow={(me) => isKitchen(me) || isOwner(me)}>
            <KitchenLayout>
              <KitchenPage />
            </KitchenLayout>
          </RequireAuth>
        }
      />

      <Route path="/admin" element={adminPage(<AdminDashboardPage />)} />
      <Route path="/admin/registrations" element={adminPage(<RegistrationsPage />)} />
      <Route path="/admin/registrations/:id" element={adminPage(<RegistrationDetailPage />)} />
      <Route path="/admin/support" element={adminPage(<SupportRequestsPage />)} />

      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}
