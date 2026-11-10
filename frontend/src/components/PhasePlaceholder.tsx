interface PhasePlaceholderProps {
  title: string;
  phase: string;
  description: string;
}

/**
 * Honest placeholder for screens that belong to a later phase.
 * It contains no fake data and no buttons that pretend to work.
 */
export default function PhasePlaceholder({ title, phase, description }: PhasePlaceholderProps) {
  return (
    <div className="rounded-lg border border-dashed border-slate-300 bg-white p-8 text-center">
      <h1 className="text-xl font-semibold text-slate-900">{title}</h1>
      <p className="mt-2 text-sm text-slate-600">{description}</p>
      <p className="mt-4 text-xs uppercase tracking-wide text-slate-400">Built in {phase}</p>
    </div>
  );
}
