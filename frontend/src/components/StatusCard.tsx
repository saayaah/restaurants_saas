import type { ReactNode } from "react";

interface StatusCardProps {
  title: string;
  children: ReactNode;
}

/** A content card. Titles are sentence case, with no all-caps labels. */
export default function StatusCard({ title, children }: StatusCardProps) {
  return (
    <section className="rounded-card border border-slate-200 bg-white p-5 shadow-sm md:p-6">
      <h2 className="mb-3 text-base font-semibold text-slate-900">{title}</h2>
      <div className="text-slate-800">{children}</div>
    </section>
  );
}
