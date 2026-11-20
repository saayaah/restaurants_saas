import { useEffect, useState, type FormEvent } from "react";
import StatusCard from "../../components/StatusCard";
import { Button, ErrorBanner, Field, SuccessBanner, TextArea, TextInput } from "../../components/Form";
import { ownerApi } from "../../services/owner";
import { errorMessage } from "../../services/errors";
import type { RestaurantSettings } from "../../types/api";

/** Restaurant details and ordering options. Only dine-in is offered for now. */
export default function SettingsPage() {
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [settings, setSettings] = useState<RestaurantSettings | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    Promise.all([ownerApi.profile(), ownerApi.settings()])
      .then(([profile, s]) => {
        setName(profile.name);
        setDescription(profile.description);
        setSettings(s);
      })
      .catch((err) => setError(errorMessage(err)));
  }, []);

  async function saveProfile(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await ownerApi.updateProfile({ name: name.trim(), description: description.trim() });
      setNotice("Restaurant details saved.");
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function saveSettings(event: FormEvent) {
    event.preventDefault();
    if (!settings) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const updated = await ownerApi.updateSettings({
        enabled_modes: ["dine_in"],
        accepts_orders: settings.accepts_orders,
        bill_request_enabled: settings.bill_request_enabled,
      });
      setSettings(updated);
      setNotice("Settings saved.");
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="max-w-3xl space-y-6">
      <h1 className="text-2xl font-semibold text-slate-900">Restaurant profile and settings</h1>
      <ErrorBanner message={error} />
      <SuccessBanner message={notice} />

      <StatusCard title="Details">
        <form onSubmit={saveProfile} className="space-y-4">
          <Field label="Restaurant name">
            <TextInput value={name} onChange={(e) => setName(e.target.value)} maxLength={120} required />
          </Field>
          <Field label="Description">
            <TextArea rows={4} value={description} onChange={(e) => setDescription(e.target.value)} maxLength={2000} />
          </Field>
          <Button type="submit" disabled={busy}>Save details</Button>
        </form>
      </StatusCard>

      {settings && (
        <StatusCard title="Ordering">
          <form onSubmit={saveSettings} className="space-y-5">
            <p className="text-sm text-slate-700">
              Guests order at their table: each table has its own QR code, so they never type a table number.
            </p>

            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={settings.bill_request_enabled}
                onChange={(e) => setSettings({ ...settings, bill_request_enabled: e.target.checked })}
              />
              Let customers press Request Bill
            </label>

            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={settings.accepts_orders}
                onChange={(e) => setSettings({ ...settings, accepts_orders: e.target.checked })}
              />
              Accept orders (only takes effect once the restaurant is approved)
            </label>

            <Button type="submit" disabled={busy}>Save settings</Button>
          </form>
        </StatusCard>
      )}
    </div>
  );
}
