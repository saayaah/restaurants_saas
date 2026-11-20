import type { ReactNode } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../app/AuthContext";
import { Button } from "../components/Form";

export interface NavItem {
  to: string;
  label: string;
}

interface DashboardLayoutProps {
  title: string;
  navItems: NavItem[];
  children: ReactNode;
}

/** Shared responsive shell for the owner dashboard and the Super Admin dashboard. */
export default function DashboardLayout({ title, navItems, children }: DashboardLayoutProps) {
  const { signOut } = useAuth();
  const navigate = useNavigate();

  function handleSignOut() {
    signOut();
    navigate("/login", { replace: true });
  }

  return (
    <div className="min-h-screen bg-slate-100 md:flex">
      <aside className="border-b border-slate-200 bg-white md:w-60 md:border-b-0 md:border-r">
        <div className="flex items-center justify-between px-5 py-4">
          <span className="text-base font-bold text-brand-forest">{title}</span>
          <Button variant="ghost" className="px-3 py-1.5 text-xs md:hidden" onClick={handleSignOut}>Sign out</Button>
        </div>
        <nav aria-label="Main" className="flex gap-1 overflow-x-auto px-3 pb-3 md:flex-col md:pb-0">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/owner" || item.to === "/admin"}
              className={({ isActive }) =>
                `whitespace-nowrap rounded-control px-3.5 py-2.5 text-sm font-medium transition-colors ${
                  isActive ? "bg-brand-forest text-white" : "text-slate-700 hover:bg-brand-soft hover:text-brand-dark"
                }`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
        <div className="hidden px-5 py-4 md:block">
          <Button variant="ghost" className="w-full text-xs" onClick={handleSignOut}>Sign out</Button>
        </div>
      </aside>
      <main className="flex-1 p-4 md:p-8">{children}</main>
    </div>
  );
}
