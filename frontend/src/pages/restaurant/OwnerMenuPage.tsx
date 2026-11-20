import { imagesApi } from "../../services/images";
import { useEffect, useState, type FormEvent } from "react";
import StatusCard from "../../components/StatusCard";
import { Button, ErrorBanner, Field, SuccessBanner, TextArea, TextInput } from "../../components/Form";
import { ownerApi } from "../../services/owner";
import { errorMessage } from "../../services/errors";
import type { MenuCategory, MenuItemRecord, ModifierGroupItem } from "../../types/api";

export default function OwnerMenuPage() {
  const [categories, setCategories] = useState<MenuCategory[]>([]);
  const [items, setItems] = useState<MenuItemRecord[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  async function load() {
    try {
      const [c, i] = await Promise.all([ownerApi.categories(), ownerApi.items()]);
      setCategories(c);
      setItems(i);
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  useEffect(() => {
    load();
  }, []);

  function report(message: string) {
    setNotice(message);
    setError(null);
  }

  return (
    <div className="max-w-4xl space-y-6">
      <h1 className="text-2xl font-semibold text-slate-900">Menu</h1>
      <ErrorBanner message={error} />
      <SuccessBanner message={notice} />

      <CategoryPanel
        categories={categories}
        onChanged={async (message) => {
          report(message);
          await load();
        }}
        onError={setError}
      />

      <ItemPanel
        categories={categories}
        items={items}
        onChanged={async (message) => {
          report(message);
          await load();
        }}
        onError={setError}
      />
    </div>
  );
}

interface PanelProps {
  onChanged: (message: string) => Promise<void>;
  onError: (message: string | null) => void;
}

function CategoryPanel({ categories, onChanged, onError }: PanelProps & { categories: MenuCategory[] }) {
  const [name, setName] = useState("");
  const [sortOrder, setSortOrder] = useState("0");
  const [busy, setBusy] = useState(false);

  async function add(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    onError(null);
    try {
      await ownerApi.createCategory(name.trim(), Number(sortOrder) || 0);
      setName("");
      await onChanged("Category added.");
    } catch (err) {
      onError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function toggle(category: MenuCategory) {
    try {
      await ownerApi.updateCategory(category.id, { is_active: !category.is_active });
      await onChanged(category.is_active ? "Category hidden from customers." : "Category shown to customers.");
    } catch (err) {
      onError(errorMessage(err));
    }
  }

  return (
    <StatusCard title="Categories">
      <form onSubmit={add} className="mb-4 flex flex-wrap items-end gap-3">
        <Field label="Name">
          <TextInput value={name} onChange={(e) => setName(e.target.value)} maxLength={120} required />
        </Field>
        <Field label="Order">
          <TextInput type="number" min={0} value={sortOrder} onChange={(e) => setSortOrder(e.target.value)} className="w-24" />
        </Field>
        <Button type="submit" disabled={busy}>Add category</Button>
      </form>
      {categories.length === 0 && <p className="text-sm text-slate-600">No categories yet.</p>}
      <ul className="divide-y divide-slate-200 text-sm">
        {categories.map((c) => (
          <li key={c.id} className="flex items-center justify-between py-2">
            <span className={c.is_active ? "" : "text-slate-400 line-through"}>{c.name}</span>
            <Button variant="ghost" className="px-3 py-1 text-xs" onClick={() => toggle(c)}>
              {c.is_active ? "Hide" : "Show"}
            </Button>
          </li>
        ))}
      </ul>
    </StatusCard>
  );
}

function ItemPanel({
  categories,
  items,
  onChanged,
  onError,
}: PanelProps & { categories: MenuCategory[]; items: MenuItemRecord[] }) {
  const [categoryId, setCategoryId] = useState("");
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [price, setPrice] = useState("");
  const [busy, setBusy] = useState(false);

  const usableCategory = categoryId || categories[0]?.id || "";

  async function add(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    onError(null);
    try {
      await ownerApi.createItem({
        category_id: usableCategory,
        name: name.trim(),
        description: description.trim(),
        price_rupees: price.trim(),
        is_available: true,
      });
      setName("");
      setDescription("");
      setPrice("");
      await onChanged("Item added.");
    } catch (err) {
      onError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <StatusCard title="Add an item">
        {categories.length === 0 ? (
          <p className="text-sm text-slate-600">Add a category first.</p>
        ) : (
          <form onSubmit={add} className="grid gap-3 sm:grid-cols-2">
            <Field label="Category">
              <select
                className="w-full rounded-md border border-slate-300 bg-white px-3 py-2"
                value={usableCategory}
                onChange={(e) => setCategoryId(e.target.value)}
              >
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>{c.name}</option>
                ))}
              </select>
            </Field>
            <Field label="Name">
              <TextInput value={name} onChange={(e) => setName(e.target.value)} maxLength={120} required />
            </Field>
            <Field label="Price (₹)" hint="Between 1 and 50,000">
              <TextInput inputMode="decimal" value={price} onChange={(e) => setPrice(e.target.value)} required />
            </Field>
            <Field label="Description (optional)">
              <TextArea rows={2} value={description} onChange={(e) => setDescription(e.target.value)} maxLength={1000} />
            </Field>
            <div className="sm:col-span-2">
              <Button type="submit" disabled={busy}>Add item</Button>
            </div>
          </form>
        )}
      </StatusCard>

      <StatusCard title="Items">
        {items.length === 0 && <p className="text-sm text-slate-600">No items yet.</p>}
        <ul className="space-y-4">
          {items.map((item) => (
            <ItemRow key={item.id} item={item} onChanged={onChanged} onError={onError} />
          ))}
        </ul>
      </StatusCard>
    </>
  );
}

function ItemRow({ item, onChanged, onError }: PanelProps & { item: MenuItemRecord }) {
  const [editPrice, setEditPrice] = useState(item.price);
  const [showModifiers, setShowModifiers] = useState(false);

  async function run(action: () => Promise<unknown>, message: string) {
    onError(null);
    try {
      await action();
      await onChanged(message);
    } catch (err) {
      onError(errorMessage(err));
    }
  }

  return (
    <li className="rounded-md border border-slate-200 p-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <div className={`font-medium ${item.is_active ? "" : "text-slate-400 line-through"}`}>
            {item.name} <span className="text-xs text-slate-500">· {item.category_name}</span>
          </div>
          <div className="text-sm text-slate-600">₹{item.price}{!item.is_available && " · sold out"}</div>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button variant="ghost" className="px-3 py-1 text-xs" onClick={() => run(() => ownerApi.updateItem(item.id, { is_available: !item.is_available }), item.is_available ? "Marked sold out." : "Marked available.")}>
            {item.is_available ? "Mark sold out" : "Mark available"}
          </Button>
          <Button variant="ghost" className="px-3 py-1 text-xs" onClick={() => run(() => ownerApi.updateItem(item.id, { is_active: !item.is_active }), item.is_active ? "Item hidden." : "Item shown.")}>
            {item.is_active ? "Hide" : "Show"}
          </Button>
          <Button variant="ghost" className="px-3 py-1 text-xs" onClick={() => setShowModifiers(!showModifiers)}>
            {showModifiers ? "Close options" : "Options"}
          </Button>
        </div>
      </div>
      <div className="mt-2 flex items-center gap-2 text-sm">
        <span>New price ₹</span>
        <TextInput className="w-28" inputMode="decimal" value={editPrice} onChange={(e) => setEditPrice(e.target.value)} />
        <Button variant="ghost" className="px-3 py-1 text-xs" onClick={() => run(() => ownerApi.updateItem(item.id, { price_rupees: editPrice.trim() }), "Price updated.")}>
          Save price
        </Button>
      </div>
      <div className="flex items-center gap-3 text-sm">
        {(item as { image_url?: string | null }).image_url && (
          <img src={(item as { image_url?: string | null }).image_url as string} alt="" className="h-12 w-12 rounded object-cover" />
        )}
        <label className="cursor-pointer text-xs text-blue-700 underline">
          {(item as { image_url?: string | null }).image_url ? "Change photo" : "Add photo"}
          <input
            type="file"
            accept="image/png,image/jpeg,image/webp"
            className="hidden"
            onChange={async (e) => {
              const file = e.target.files?.[0];
              if (!file) return;
              try {
                await imagesApi.upload("ITEM", file, item.id);
                await onChanged("Photo saved.");
              } catch (err) {
                onError(err instanceof Error ? err.message : "Could not upload the photo.");
              }
            }}
          />
        </label>
      </div>
      {showModifiers && <ModifierPanel item={item} onChanged={onChanged} onError={onError} />}
    </li>
  );
}

function ModifierPanel({ item, onChanged, onError }: PanelProps & { item: MenuItemRecord }) {
  const [groupName, setGroupName] = useState("");
  const [minSelect, setMinSelect] = useState("0");
  const [maxSelect, setMaxSelect] = useState("1");
  const [required, setRequired] = useState(false);

  async function addGroup(event: FormEvent) {
    event.preventDefault();
    onError(null);
    try {
      await ownerApi.createModifierGroup(item.id, {
        name: groupName.trim(),
        min_select: Number(minSelect),
        max_select: Number(maxSelect),
        is_required: required,
      });
      setGroupName("");
      await onChanged("Option group added.");
    } catch (err) {
      onError(errorMessage(err));
    }
  }

  return (
    <div className="mt-3 space-y-4 border-t border-slate-200 pt-3">
      {item.modifier_groups.map((group) => (
        <GroupView key={group.id} group={group} onChanged={onChanged} onError={onError} />
      ))}
      <form onSubmit={addGroup} className="flex flex-wrap items-end gap-2 text-sm">
        <Field label="New option group">
          <TextInput value={groupName} onChange={(e) => setGroupName(e.target.value)} maxLength={80} required />
        </Field>
        <Field label="Min">
          <TextInput type="number" min={0} value={minSelect} onChange={(e) => setMinSelect(e.target.value)} className="w-20" />
        </Field>
        <Field label="Max">
          <TextInput type="number" min={1} value={maxSelect} onChange={(e) => setMaxSelect(e.target.value)} className="w-20" />
        </Field>
        <label className="flex items-center gap-1 pb-2">
          <input type="checkbox" checked={required} onChange={(e) => setRequired(e.target.checked)} /> Required
        </label>
        <Button type="submit">Add group</Button>
      </form>
    </div>
  );
}

function GroupView({ group, onChanged, onError }: PanelProps & { group: ModifierGroupItem }) {
  const [optionName, setOptionName] = useState("");
  const [extra, setExtra] = useState("0");

  async function addOption(event: FormEvent) {
    event.preventDefault();
    onError(null);
    try {
      await ownerApi.createModifierOption(group.id, { name: optionName.trim(), extra_price_rupees: extra.trim() || "0" });
      setOptionName("");
      setExtra("0");
      await onChanged("Option added.");
    } catch (err) {
      onError(errorMessage(err));
    }
  }

  return (
    <div className="rounded-md bg-slate-50 p-3 text-sm">
      <div className="font-medium">
        {group.name}{" "}
        <span className="text-xs text-slate-500">
          choose {group.min_select}–{group.max_select}{group.is_required ? ", required" : ""}
        </span>
      </div>
      <ul className="mt-2 space-y-1">
        {group.options.map((option) => (
          <li key={option.id} className="flex items-center justify-between">
            <span className={option.is_active ? "" : "text-slate-400 line-through"}>
              {option.name} {Number(option.extra_price) > 0 && `(+₹${option.extra_price})`}
              {!option.is_available && " · unavailable"}
            </span>
            <Button
              variant="ghost"
              className="px-2 py-0.5 text-xs"
              onClick={async () => {
                onError(null);
                try {
                  await ownerApi.updateModifierOption(option.id, { is_available: !option.is_available });
                  await onChanged("Option updated.");
                } catch (err) {
                  onError(errorMessage(err));
                }
              }}
            >
              {option.is_available ? "Unavailable" : "Available"}
            </Button>
          </li>
        ))}
      </ul>
      <form onSubmit={addOption} className="mt-2 flex flex-wrap items-end gap-2">
        <TextInput placeholder="Option name" value={optionName} onChange={(e) => setOptionName(e.target.value)} maxLength={80} required className="w-44" />
        <TextInput placeholder="Extra ₹" inputMode="decimal" value={extra} onChange={(e) => setExtra(e.target.value)} className="w-24" />
        <Button type="submit" className="px-3 py-1 text-xs">Add option</Button>
      </form>
    </div>
  );
}
