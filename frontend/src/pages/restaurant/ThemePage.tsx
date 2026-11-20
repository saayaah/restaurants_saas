import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import ColorPalette from "../../components/ColorPalette";
import StatusCard from "../../components/StatusCard";
import { Button, ErrorBanner, Field, SuccessBanner, TextInput } from "../../components/Form";
import { brandingApi, type Branding } from "../../services/branding";
import { errorMessage, errorCodeOf } from "../../services/errors";
import { drawTableCard } from "../../app/tableCard";
import { imagesApi } from "../../services/images";
import { contrastRatio, textOn } from "../../app/contrast";

const TEXT_FIELDS: { key: "title" | "subtitle" | "category"; label: string }[] = [
  { key: "title", label: "Menu title" },
  { key: "subtitle", label: "Menu subtitle" },
  { key: "category", label: "Category heading" },
];

const FRAME_STYLES: { key: Branding["frame_style"]; label: string; note: string }[] = [
  { key: "CLASSIC", label: "Classic", note: "One border" },
  { key: "ROUNDED", label: "Rounded", note: "Soft corners" },
  { key: "DOUBLE", label: "Double line", note: "Menu-card look" },
  { key: "RIBBON", label: "Ribbon", note: "Header on a band" },
  { key: "CORNERS", label: "Corners", note: "Accent corners" },
];

/** Look and feel for the guest menu. Shown after sign-in; the owner may skip it and return later. */
export default function ThemePage() {
  const navigate = useNavigate();
  const [branding, setBranding] = useState<Branding | null>(null);
  const [active, setActive] = useState<"primary" | "title" | "subtitle" | "category">("primary");
  const [sample, setSample] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    brandingApi.get().then(setBranding).catch((err) => setError(errorMessage(err)));
  }, []);

  // Live preview of the printed card. Uses the same drawing code as the download.
  useEffect(() => {
    if (!branding) return;
    let cancelled = false;
    const timer = window.setTimeout(() => {
      drawTableCard({
        frameBackground: branding.frame_background,
        frameText: branding.frame_text,
        frameStyle: branding.frame_style,
        accent: branding.frame_accent,
        font: branding.frame_font,
        headerSize: branding.header_size,
        headerText: branding.header_text,
        footerText: branding.footer_text,
        platformFooter: "Restaurant SaaS",
        restaurantName: "Your restaurant",
        tableNumber: "12",
        url: `${window.location.origin}/t/sample`,
      })
        .then((src) => !cancelled && setSample(src))
        .catch(() => undefined);
    }, 250);
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [branding]);

  if (!branding) return <p className="p-6 text-slate-600">{error ?? "Loading…"}</p>;

  const background = branding.dark_mode === "DARK" ? "#111111" : "#FFFFFF";
  const primaryText = textOn(branding.primary);

  async function save(finish: boolean) {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const saved = await brandingApi.update({
        template: branding!.template,
        dark_mode: branding!.dark_mode,
        price_style: branding!.price_style,
        primary: branding!.primary,
        title: branding!.title,
        subtitle: branding!.subtitle,
        category: branding!.category,
        frame_background: branding!.frame_background,
        frame_text: branding!.frame_text,
        frame_accent: branding!.frame_accent,
        frame_style: branding!.frame_style,
        frame_font: branding!.frame_font,
        header_size: branding!.header_size,
        header_text: branding!.header_text,
        footer_text: branding!.footer_text,
        setup_done: finish,
      });
      setBranding(saved);
      setNotice(finish ? "Look saved." : "Saved.");
      if (finish) navigate("/owner", { replace: true });
    } catch (err) {
      setError(errorMessage(err));
      if (errorCodeOf(err) === "LOW_CONTRAST") setNotice(null);
    } finally {
      setBusy(false);
    }
  }

  async function uploadPicture(kind: "LOGO" | "BACKGROUND", file?: File) {
    if (!file) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await imagesApi.upload(kind, file);
      setBranding(await brandingApi.get());
      setNotice(kind === "LOGO" ? "Logo saved." : "Background saved.");
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  function set<K extends keyof Branding>(key: K, value: Branding[K]) {
    setBranding({ ...branding!, [key]: value });
  }

  return (
    <div className="grid gap-6 lg:grid-cols-[1fr_300px]">
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">Customise your menu look</h1>
          <p className="text-sm text-slate-600">
            This is optional. Customers see this look on your QR menu. You can change it later under Profile &amp; settings.
          </p>
        </div>
        <ErrorBanner message={error} />
        <SuccessBanner message={notice} />

        <StatusCard title="Colours">
          <div className="space-y-4">
            <div className="flex flex-wrap gap-2">
              {[
                { key: "primary" as const, label: "Buttons and highlights" },
                ...TEXT_FIELDS.map((f) => ({ key: f.key, label: f.label })),
              ].map((item) => (
                <button
                  key={item.key}
                  type="button"
                  onClick={() => setActive(item.key)}
                  className={`rounded-md border px-3 py-1 text-sm ${active === item.key ? "border-slate-900 bg-slate-900 text-white" : "border-slate-300"}`}
                >
                  {item.label}
                </button>
              ))}
            </div>

            <ColorPalette
              value={branding[active]}
              onChange={(hex) => set(active, hex)}
            />

            {active !== "primary" && (
              <p className="text-sm">
                Contrast on the {branding.dark_mode === "DARK" ? "dark" : "light"} background:{" "}
                <strong>{contrastRatio(branding[active], background).toFixed(1)}:1</strong>{" "}
                {contrastRatio(branding[active], background) >= 4.5 ? "(readable)" : "(too faint: needs 4.5:1)"}
              </p>
            )}
          </div>
        </StatusCard>

        <StatusCard title="Style">
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Template">
              <select className="w-full rounded-md border border-slate-300 bg-white px-3 py-2" value={branding.template} onChange={(e) => set("template", e.target.value as Branding["template"])}>
                <option value="CLASSIC">Classic</option>
                <option value="MODERN">Modern</option>
              </select>
            </Field>
            <Field label="Dark mode">
              <select className="w-full rounded-md border border-slate-300 bg-white px-3 py-2" value={branding.dark_mode} onChange={(e) => set("dark_mode", e.target.value as Branding["dark_mode"])}>
                <option value="LIGHT">Always light</option>
                <option value="DARK">Always dark</option>
                <option value="SYSTEM">Follow the customer's phone</option>
              </select>
            </Field>
            <Field label="Prices">
              <select className="w-full rounded-md border border-slate-300 bg-white px-3 py-2" value={branding.price_style} onChange={(e) => set("price_style", e.target.value as Branding["price_style"])}>
                <option value="FULL">Full (₹180.00)</option>
                <option value="SHORT">Short (₹180)</option>
              </select>
            </Field>
          </div>
        </StatusCard>

        <StatusCard title="Logo and background">
          <div className="grid gap-6 sm:grid-cols-2">
            <div className="space-y-2">
              <p className="text-sm font-medium text-slate-700">Logo</p>
              {branding.logo_id ? (
                <img src={`/api/v1/public/images/${branding.logo_id}/`} alt="Restaurant logo" className="h-24 rounded border border-slate-200 object-contain" />
              ) : (
                <p className="text-xs text-slate-500">No logo yet.</p>
              )}
              <input type="file" accept="image/png,image/jpeg,image/webp" disabled={busy} className="text-sm" onChange={(e) => uploadPicture("LOGO", e.target.files?.[0])} />
            </div>
            <div className="space-y-2">
              <p className="text-sm font-medium text-slate-700">Background</p>
              {branding.background_id ? (
                <img src={`/api/v1/public/images/${branding.background_id}/`} alt="Menu background" className="h-24 w-full rounded border border-slate-200 object-cover" />
              ) : (
                <p className="text-xs text-slate-500">No background yet.</p>
              )}
              <input type="file" accept="image/png,image/jpeg,image/webp" disabled={busy} className="text-sm" onChange={(e) => uploadPicture("BACKGROUND", e.target.files?.[0])} />
            </div>
          </div>
          <p className="mt-3 text-xs text-slate-500">PNG, JPG or WebP, up to 2 MB. Pictures are resized automatically.</p>
        </StatusCard>

        <StatusCard title="Printed table card (13 × 18 cm)">
          <div className="grid gap-5 lg:grid-cols-[1fr_280px]">
            <div className="space-y-5">
              <Field label="Frame style">
                <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
                  {FRAME_STYLES.map((st) => (
                    <button
                      key={st.key}
                      type="button"
                      onClick={() => set("frame_style", st.key)}
                      className={`rounded-md border p-2 text-left text-sm ${branding.frame_style === st.key ? "border-slate-900 ring-2 ring-slate-900" : "border-slate-300"}`}
                    >
                      <div className="font-medium">{st.label}</div>
                      <div className="text-xs text-slate-500">{st.note}</div>
                    </button>
                  ))}
                </div>
              </Field>

              <Field label="Accent colour" hint="Used for the border, ribbon or corners">
                <ColorPalette value={branding.frame_accent} onChange={(hex) => set("frame_accent", hex)} />
              </Field>

              <Field label="Card background">
                <ColorPalette value={branding.frame_background} onChange={(hex) => set("frame_background", hex)} />
              </Field>

              <Field label="Card text colour">
                <ColorPalette value={branding.frame_text} onChange={(hex) => set("frame_text", hex)} />
              </Field>

              <div className="grid gap-4 sm:grid-cols-2">
                <Field label="Font">
                  <select className="w-full rounded-md border border-slate-300 bg-white px-3 py-2" value={branding.frame_font} onChange={(e) => set("frame_font", e.target.value as Branding["frame_font"])}>
                    <option value="SANS">Clean (sans-serif)</option>
                    <option value="SERIF">Classic (serif)</option>
                  </select>
                </Field>
                <Field label="Header size">
                  <select className="w-full rounded-md border border-slate-300 bg-white px-3 py-2" value={branding.header_size} onChange={(e) => set("header_size", e.target.value as Branding["header_size"])}>
                    <option value="SMALL">Small</option>
                    <option value="MEDIUM">Medium</option>
                    <option value="LARGE">Large</option>
                  </select>
                </Field>
              </div>

              <Field label="Header text" hint="Shown at the top of the card. Leave empty to use your name.">
                <TextInput value={branding.header_text} maxLength={60} onChange={(e) => set("header_text", e.target.value)} />
              </Field>
              <Field label="Footer text" hint="Shown under the table number.">
                <TextInput value={branding.footer_text} maxLength={60} onChange={(e) => set("footer_text", e.target.value)} />
              </Field>
              <p className="text-xs text-slate-500">The QR code is always black, so it scans reliably. The platform name is printed at the bottom.</p>
            </div>

            <div className="space-y-2">
              <p className="text-sm font-medium text-slate-700">Live preview</p>
              {sample ? (
                <img src={sample} alt="Card preview" className="w-full rounded border border-slate-200 shadow-sm" />
              ) : (
                <div className="flex h-72 items-center justify-center rounded border border-dashed border-slate-300 text-xs text-slate-500">Drawing preview…</div>
              )}
            </div>
          </div>
        </StatusCard>

        <div className="flex flex-wrap gap-3">
          <Button disabled={busy} onClick={() => save(true)}>Save and continue</Button>
          <Button variant="ghost" disabled={busy} onClick={() => save(false)}>Save for now</Button>
          <Button variant="ghost" disabled={busy} onClick={() => save(true)}>Skip for now</Button>
        </div>
      </div>

      <aside className="space-y-3">
        <p className="text-sm font-medium text-slate-700">Preview</p>
        <div className="mx-auto w-64 overflow-hidden rounded-[2rem] border-4 border-slate-800 shadow-lg" style={{ backgroundColor: background }}>
          <div className="px-4 pb-3 pt-6" style={{ backgroundColor: branding.primary, color: primaryText }}>
            <div className="text-xs opacity-80">Scan to order</div>
            <div className="text-lg font-semibold">Your restaurant</div>
          </div>
          <div className="space-y-3 p-4">
            <h2 className="text-base font-semibold" style={{ color: branding.title }}>Menu</h2>
            <p className="text-xs" style={{ color: branding.subtitle }}>Fresh, made to order</p>
            <h3 className="pt-2 text-xs font-bold uppercase tracking-wide" style={{ color: branding.category }}>Mains</h3>
            {[["Masala dosa", branding.price_style === "FULL" ? "₹120.00" : "₹120"], ["Chicken biryani", branding.price_style === "FULL" ? "₹180.00" : "₹180"]].map(([name, price]) => (
              <div key={name} className="flex justify-between rounded-md border border-slate-200 p-2 text-sm" style={{ color: branding.title }}>
                <span>{name}</span>
                <span style={{ color: branding.primary }}>{price}</span>
              </div>
            ))}
            <div className="rounded-md py-2 text-center text-sm font-medium" style={{ backgroundColor: branding.primary, color: primaryText }}>
              Cart (0)
            </div>
          </div>
        </div>
      </aside>
    </div>
  );
}
