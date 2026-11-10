import { useEffect, useState, type FormEvent } from "react";
import StatusCard from "../../components/StatusCard";
import { Button, ErrorBanner, Field, SuccessBanner, TextArea, TextInput } from "../../components/Form";
import { ownerApi } from "../../services/owner";
import { errorMessage } from "../../services/errors";
import type { RestaurantSettings } from "../../types/api";

const MODES: { value: string; label: string; note?: string }[] = [
  { value: "dine_in", label: "Dine-in (table service)" },
  { value: "self_service", label: "Self-service" },
  { value: "delivery", label: "Delivery", note: "The delivery address form is built in a later phase." },
];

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
        enabled_modes: settings.enabled_modes,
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

  function toggleMode(mode: string) {
    if (!settings) return;
    const modes = settings.enabled_modes.includes(mode)
      ? settings.enabled_modes.filter((m) => m !== mode)
      : [...settings.enabled_modes, mode];
    setSettings({ ...settings, enabled_modes: modes });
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
            <fieldset className="space-y-2">
              <legend className="mb-2 text-sm font-medium text-slate-700">Ordering modes you offer</legend>
              {MODES.map((mode) => (
                <label key={mode.value} className="flex items-start gap-2 text-sm">
                  <input
                    type="checkbox"
                    className="mt-1"
                    checked={settings.enabled_modes.includes(mode.value)}
                    onChange={() => toggleMode(mode.value)}
                  />
                  <span>
                    {mode.label}
                    {mode.note && <span className="block text-xs text-slate-500">{mode.note}</span>}
                  </span>
                </label>
              ))}
            </fieldset>

            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={settings.bill_request_enabled}
                onChange={(e) => setSettings({ ...settings, bill_request_enabled: e.target.checked })}
              />
              Let customers press Request Bill (D-015)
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
