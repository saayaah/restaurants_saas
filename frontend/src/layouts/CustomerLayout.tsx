import type { ReactNode } from "react";

export default function CustomerLayout({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-screen bg-slate-50">
      <header className="sticky top-0 z-10 border-b border-slate-200 bg-white px-4 py-3">
        <span className="text-base font-semibold text-slate-900">Menu</span>
      </header>
      <main className="mx-auto max-w-xl p-4">{children}</main>
    </div>
  );
}
