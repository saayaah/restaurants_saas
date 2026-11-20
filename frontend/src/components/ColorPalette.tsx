import { useMemo } from "react";

/** Colour picker: a mixing palette of hues and lightness, plus the device's full colour picker. */
export function hslToHex(h: number, s: number, l: number): string {
  const a = (s * Math.min(l, 1 - l)) / 100;
  const f = (n: number) => {
    const k = (n + h / 30) % 12;
    const c = l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1));
    return Math.round(c * 255).toString(16).padStart(2, "0");
  };
  return `#${f(0)}${f(8)}${f(4)}`.toUpperCase();
}

interface Props {
  value: string;
  onChange: (hex: string) => void;
}

export default function ColorPalette({ value, onChange }: Props) {
  const swatches = useMemo(() => {
    const rows: string[][] = [];
    const lightness = [0.92, 0.75, 0.55, 0.38, 0.22, 0.1];
    for (const l of lightness) {
      const row: string[] = [];
      for (let hue = 0; hue < 360; hue += 30) row.push(hslToHex(hue, 80, l));
      rows.push(row);
    }
    return rows;
  }, []);

  return (
    <div className="space-y-2">
      <div className="grid grid-cols-12 gap-1">
        {swatches.flat().map((hex) => (
          <button
            key={hex}
            type="button"
            title={hex}
            aria-label={`Choose ${hex}`}
            onClick={() => onChange(hex)}
            className={`h-5 rounded-sm ${value.toUpperCase() === hex ? "ring-2 ring-slate-900 ring-offset-1" : ""}`}
            style={{ backgroundColor: hex }}
          />
        ))}
      </div>
      <label className="flex items-center gap-2 text-xs text-slate-600">
        Full colour picker
        <input type="color" value={value} onChange={(e) => onChange(e.target.value.toUpperCase())} className="h-8 w-14 cursor-pointer" />
        <span className="font-mono">{value.toUpperCase()}</span>
      </label>
    </div>
  );
}
