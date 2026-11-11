import { useEffect, useRef, useState, type FormEvent } from "react";
import { toDataURL } from "qrcode";
import StatusCard from "../../components/StatusCard";
import { Button, ErrorBanner, Field, SuccessBanner, TextInput } from "../../components/Form";
import { ownerApi } from "../../services/owner";
import { errorMessage } from "../../services/errors";
import type { QRInfo, TableRecord } from "../../types/api";

export default function TablesPage() {
  const [tables, setTables] = useState<TableRecord[]>([]);
  const [qr, setQr] = useState<QRInfo | null>(null);
  const [qrImage, setQrImage] = useState<string | null>(null);
  const [number, setNumber] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const printRef = useRef<HTMLDivElement>(null);

  async function load() {
    try {
      const [t, q] = await Promise.all([ownerApi.tables(), ownerApi.qr()]);
      setTables(t);
      setQr(q);
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  useEffect(() => {
    load();
  }, []);

  // The QR encodes the public menu link. The table number is never in the QR (D-002).
  useEffect(() => {
    if (!qr) return;
    const url = `${window.location.origin}${qr.path}`;
    toDataURL(url, { width: 320, margin: 2 })
      .then(setQrImage)
      .catch(() => setError("Could not draw the QR code."));
  }, [qr]);

  async function addTable(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await ownerApi.createTable(number.trim());
      setNumber("");
      setNotice("Table added.");
      setTables(await ownerApi.tables());
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function toggleTable(table: TableRecord) {
    setError(null);
    try {
      await ownerApi.updateTable(table.id, { is_active: !table.is_active });
      setTables(await ownerApi.tables());
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  async function regenerate() {
    if (!window.confirm("Create a new QR code? The current one will stop working immediately.")) return;
    setBusy(true);
    setError(null);
    try {
      setQr(await ownerApi.regenerateQr());
      setNotice("New QR code created. Print it and replace the old one on every table.");
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  function printQr() {
    const content = printRef.current?.innerHTML;
    if (!content) return;
    const win = window.open("", "_blank", "width=600,height=700");
    if (!win) return;
    win.document.write(`<html><head><title>Table QR</title></head><body style="font-family:sans-serif;text-align:center">${content}</body></html>`);
    win.document.close();
    win.focus();
    win.print();
  }

  return (
    <div className="max-w-4xl space-y-6">
      <h1 className="text-2xl font-semibold text-slate-900">Tables and QR code</h1>
      <ErrorBanner message={error} />
      <SuccessBanner message={notice} />

      <StatusCard title="Shared QR code">
        <p className="mb-3 text-sm text-slate-600">
          Every table shows this same code. Customers enter their table number after scanning, and the server checks it.
        </p>
        <div ref={printRef} className="flex flex-col items-center gap-2 rounded-md border border-slate-200 bg-white p-4">
          {qrImage && <img src={qrImage} alt="Restaurant QR code" className="h-64 w-64" />}
          <p className="text-xs text-slate-500">Scan to view the menu</p>
        </div>
        <div className="mt-3 flex flex-wrap gap-2">
          <Button onClick={printQr} disabled={!qrImage}>Print QR code</Button>
          <Button variant="danger" onClick={regenerate} disabled={busy}>Create a new QR code</Button>
        </div>
      </StatusCard>

      <StatusCard title="Tables">
        <form onSubmit={addTable} className="mb-4 flex flex-wrap items-end gap-3">
          <Field label="Table number" hint="Up to 10 characters, for example 5 or A1">
            <TextInput value={number} onChange={(e) => setNumber(e.target.value)} maxLength={10} required />
          </Field>
          <Button type="submit" disabled={busy}>Add table</Button>
        </form>
        {tables.length === 0 ? (
          <p className="text-sm text-slate-600">No tables yet.</p>
        ) : (
          <ul className="divide-y divide-slate-200 text-sm">
            {tables.map((table) => (
              <li key={table.id} className="flex items-center justify-between py-2">
                <span className={table.is_active ? "" : "text-slate-400 line-through"}>
                  Table {table.number}
                  <span className={`ml-2 rounded-full px-2 py-0.5 text-xs ${table.occupied ? "bg-amber-100 text-amber-900" : "bg-green-100 text-green-900"}`}>
                    {table.occupied ? "Guests seated" : "Free"}
                  </span>
                </span>
                <div className="flex gap-2">
                  <Button
                    variant="ghost"
                    className="px-3 py-1 text-xs"
                    disabled={table.occupied || busy}
                    title={table.occupied ? "Guests are still seated" : "Confirm the table is cleaned"}
                    onClick={async () => {
                      setError(null);
                      try {
                        await ownerApi.markTableCleaned(table.id);
                        setNotice(`Table ${table.number} marked as cleaned.`);
                        setTables(await ownerApi.tables());
                      } catch (err) {
                        setError(errorMessage(err));
                      }
                    }}
                  >
                    Mark cleaned
                  </Button>
                  <Button variant="ghost" className="px-3 py-1 text-xs" onClick={() => toggleTable(table)}>
                    {table.is_active ? "Deactivate" : "Activate"}
                  </Button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </StatusCard>
    </div>
  );
}
