/** Indian mobile number: +91 is fixed, the owner types the 10 digits only. */
export const COUNTRY_CODE = "+91";

export function toE164(digits: string): string {
  return `${COUNTRY_CODE}${digits.replace(/\D/g, "")}`;
}

interface Props {
  value: string;
  onChange: (digits: string) => void;
  required?: boolean;
  autoComplete?: string;
  hasError?: boolean;
}

export default function PhoneInput({ value, onChange, required, autoComplete, hasError }: Props) {
  return (
    <div className="flex">
      <span className="flex items-center rounded-l-md border border-r-0 border-slate-300 bg-slate-100 px-3 py-2 text-sm font-medium text-slate-700">
        {COUNTRY_CODE}
      </span>
      <input
        type="tel"
        inputMode="numeric"
        maxLength={10}
        placeholder="9876543210"
        value={value}
        required={required}
        autoComplete={autoComplete ?? "tel-national"}
        onChange={(e) => onChange(e.target.value.replace(/\D/g, "").slice(0, 10))}
        className={`w-full rounded-r-md border bg-white px-3 py-2 text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-slate-900 ${hasError ? "border-red-500" : "border-slate-300"}`}
      />
    </div>
  );
}
