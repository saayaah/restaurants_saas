import type { ReactNode } from "react";

interface StatusCardProps {
  title: string;
  children: ReactNode;
}

export default function StatusCard({ title, children }: StatusCardProps) {
  return (
    <section className="rounded-lg border border-slate-200 bg-white p-5 shadow-sm">
      <h2 className="mb-2 text-sm font-semibold uppercase tracking-wide text-slate-500">{title}</h2>
      <div className="text-slate-800">{children}</div>
    </section>
  );
}
