import { useEffect, useState, type FormEvent } from "react";
import StatusCard from "../../components/StatusCard";
import { Button, ErrorBanner, Field, SuccessBanner, TextInput } from "../../components/Form";
import { drawTableCard, qrCodePng } from "../../app/tableCard";
import { brandingApi, type Branding } from "../../services/branding";
import { ownerApi, tableCodeApi } from "../../services/owner";
import { errorMessage } from "../../services/errors";
import type { TableRecord } from "../../types/api";

/** Tables, one code per table, and the printable framed card beside each table number. */
export default function TablesPage() {
  const [tables, setTables] = useState<TableRecord[]>([]);
  const [branding, setBranding] = useState<Branding | null>(null);
  const [restaurantName, setRestaurantName] = useState("");
  const [cards, setCards] = useState<Record<string, string>>({});
  const [number, setNumber] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function load() {
    try {
      const [t, b, profile] = await Promise.all([ownerApi.tables(), brandingApi.get(), ownerApi.profile()]);
      setTables(t);
      setBranding(b);
      setRestaurantName(profile.name);
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  useEffect(() => {
    load();
  }, []);

  // Draw a card for every table that has a code, using the current frame design.
  useEffect(() => {
    if (!branding) return;
    const origin = window.location.origin;
    let cancelled = false;
    (async () => {
      const next: Record<string, string> = {};
      for (const table of tables) {
        if (!table.qr_token) continue;
        next[table.id] = await drawTableCard({
          frameBackground: branding.frame_background,
          frameText: branding.frame_text,
          headerText: branding.header_text,
          footerText: branding.footer_text,
          frameStyle: branding.frame_style,
          accent: branding.frame_accent,
          font: branding.frame_font,
          headerSize: branding.header_size,
          platformFooter: branding.platform_footer ?? "Restaurant SaaS",
          restaurantName,
          tableNumber: table.number,
          url: `${origin}/t/${table.qr_token}`,
        });
      }
      if (!cancelled) setCards(next);
    })().catch(() => !cancelled && setError("Could not draw the table cards."));
    return () => {
      cancelled = true;
    };
  }, [tables, branding, restaurantName]);

  async function addTable(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await ownerApi.createTable(number.trim());
      setNumber("");
      setNotice("Table added. Generate its code to print the card.");
      await load();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function generate(table: TableRecord, regenerate: boolean) {
    if (regenerate && !window.confirm(`Replace Table ${table.number}'s code? The printed card will stop working.`)) return;
    setError(null);
    try {
      await tableCodeApi.createCode(table.id, regenerate);
      setNotice(`Code ready for Table ${table.number}. Download and print the card.`);
      await load();
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  function download(table: TableRecord) {
    const src = cards[table.id];
    if (!src) return;
    const link = document.createElement("a");
    link.href = src;
    link.download = `table-${table.number}-card.png`;
    link.click();
  }

  async function downloadQr(table: TableRecord) {
    if (!table.qr_token) return;
    setError(null);
    try {
      const src = await qrCodePng(`${window.location.origin}/t/${table.qr_token}`);
      const link = document.createElement("a");
      link.href = src;
      link.download = `table-${table.number}-qr.png`;
      link.click();
    } catch {
      setError("Could not create the QR code image.");
    }
  }

  async function toggleTable(table: TableRecord) {
    setError(null);
    try {
      await ownerApi.updateTable(table.id, { is_active: !table.is_active });
      await load();
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  return (
    <div className="max-w-5xl space-y-6">
      <h1 className="text-2xl font-semibold text-slate-900">Tables and table cards</h1>
      <ErrorBanner message={error} />
      <SuccessBanner message={notice} />

      <StatusCard title="Add a table">
        <form onSubmit={addTable} className="flex flex-wrap items-end gap-3">
          <Field label="Table number" hint="Up to 10 characters, for example 5 or A1">
            <TextInput value={number} onChange={(e) => setNumber(e.target.value)} maxLength={10} required />
          </Field>
          <Button type="submit" disabled={busy}>Add table</Button>
        </form>
      </StatusCard>

      <StatusCard title="Tables">
        {!branding?.setup_done && (
          <p className="mb-3 rounded-md bg-amber-50 p-3 text-sm text-amber-900">
            Design the card first under Look and feel, then generate each table's code.
          </p>
        )}
        {tables.length === 0 && <p className="text-sm text-slate-600">No tables yet.</p>}
        <ul className="space-y-4">
          {tables.map((table) => (
            <li key={table.id} className="flex flex-wrap items-start gap-4 rounded-md border border-slate-200 p-3">
              <div className="min-w-[10rem] flex-1 space-y-2 text-sm">
                <div className={`font-medium ${table.is_active ? "" : "text-slate-400 line-through"}`}>
                  Table {table.number}
                  <span className={`ml-2 rounded-full px-2 py-0.5 text-xs ${table.occupied ? "bg-amber-100 text-amber-900" : "bg-green-100 text-green-900"}`}>
                    {table.occupied ? "Guests seated" : "Free"}
                  </span>
                </div>
                <div className="flex flex-wrap gap-2">
                  {!table.qr_token ? (
                    <Button className="px-3 py-1 text-xs" onClick={() => generate(table, false)}>Generate code</Button>
                  ) : (
                    <>
                      <Button variant="ghost" className="px-3 py-1 text-xs" onClick={() => download(table)} disabled={!cards[table.id]}>
                        Download card
                      </Button>
                      <Button variant="ghost" className="px-3 py-1 text-xs" onClick={() => downloadQr(table)}>
                        Download QR code
                      </Button>
                      <Button variant="ghost" className="px-3 py-1 text-xs" onClick={() => generate(table, true)}>
                        Replace code
                      </Button>
                    </>
                  )}
                  <Button variant="ghost" className="px-3 py-1 text-xs" onClick={() => toggleTable(table)}>
                    {table.is_active ? "Deactivate" : "Activate"}
                  </Button>
                </div>
              </div>
              {cards[table.id] ? (
                <img src={cards[table.id]} alt={`Card for table ${table.number}`} className="h-64 w-auto rounded border border-slate-200 shadow-sm" />
              ) : (
                <div className="flex h-64 w-44 items-center justify-center rounded border border-dashed border-slate-300 text-xs text-slate-500">
                  {table.qr_token ? "Drawing card…" : "No card yet"}
                </div>
              )}
            </li>
          ))}
        </ul>
      </StatusCard>

    </div>
  );
}
