import { useEffect, useMemo, useState, type ReactNode } from "react";
import { Link, useParams } from "react-router-dom";
import { customerApi } from "../../services/customer";
import { errorMessage } from "../../services/errors";
import { useCart } from "../../app/cart";
import { Button, ErrorBanner, Field, TextInput } from "../../components/Form";
import type { PublicItem, PublicMenu } from "../../types/api";

export default function MenuPage() {
  const { token = "" } = useParams();
  const [menu, setMenu] = useState<PublicMenu | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [selected, setSelected] = useState<PublicItem | null>(null);
  const cart = useCart(token);

  useEffect(() => {
    customerApi.menu(token).then(setMenu).catch((err) => setError(errorMessage(err)));
  }, [token]);

  const filtered = useMemo(() => {
    if (!menu) return [];
    const q = search.trim().toLowerCase();
    return menu.categories
      .map((category) => ({
        ...category,
        items: category.items.filter(
          (item) => !q || item.name.toLowerCase().includes(q) || item.description.toLowerCase().includes(q),
        ),
      }))
      .filter((category) => category.items.length > 0);
  }, [menu, search]);

  if (error) return <CustomerShell><ErrorBanner message={error} /></CustomerShell>;
  if (!menu) return <CustomerShell><p className="text-slate-600">Loading menu…</p></CustomerShell>;

  return (
    <CustomerShell
      right={
        <Link to={`/r/${token}/cart`} className="rounded-md bg-slate-900 px-3 py-1 text-sm text-white">
          Cart ({cart.count})
        </Link>
      }
    >
      <h1 className="text-xl font-semibold text-slate-900">{menu.restaurant.name}</h1>
      {menu.restaurant.description && <p className="text-sm text-slate-600">{menu.restaurant.description}</p>}
      {!menu.restaurant.accepting_orders && (
        <p className="mt-3 rounded-md bg-amber-50 p-3 text-sm text-amber-900">
          This restaurant is not taking orders right now. You can still browse the menu.
        </p>
      )}

      <div className="mt-4">
        <Field label="Search the menu">
          <TextInput value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Biryani, paneer…" />
        </Field>
      </div>

      <div className="mt-6 space-y-6">
        {filtered.map((category) => (
          <section key={category.id}>
            <h2 className="mb-2 text-sm font-semibold uppercase tracking-wide text-slate-500">{category.name}</h2>
            <ul className="space-y-2">
              {category.items.map((item) => (
                <li key={item.id}>
                  <button
                    type="button"
                    onClick={() => setSelected(item)}
                    className="flex w-full items-start justify-between gap-3 rounded-lg border border-slate-200 bg-white p-3 text-left"
                  >
                    <span>
                      <span className="block font-medium text-slate-900">{item.name}</span>
                      {item.description && <span className="block text-sm text-slate-600">{item.description}</span>}
                      {!item.is_available && <span className="block text-xs text-red-700">Sold out</span>}
                    </span>
                    <span className="whitespace-nowrap font-medium">₹{item.price}</span>
                  </button>
                </li>
              ))}
            </ul>
          </section>
        ))}
        {filtered.length === 0 && <p className="text-sm text-slate-600">No dishes match your search.</p>}
      </div>

      {selected && (
        <ItemSheet
          item={selected}
          onClose={() => setSelected(null)}
          onAdd={(line) => {
            cart.add(line);
            setSelected(null);
          }}
        />
      )}
    </CustomerShell>
  );
}

function ItemSheet({
  item,
  onClose,
  onAdd,
}: {
  item: PublicItem;
  onClose: () => void;
  onAdd: (line: { menu_item_id: string; name: string; quantity: number; option_ids: string[]; optionNames: string[] }) => void;
}) {
  const [quantity, setQuantity] = useState(1);
  const [chosen, setChosen] = useState<Record<string, string[]>>({});
  const [problem, setProblem] = useState<string | null>(null);

  function toggle(groupId: string, optionId: string, maxSelect: number, single: boolean) {
    setProblem(null);
    const existing = chosen[groupId] ?? [];
    if (existing.includes(optionId)) {
      setChosen({ ...chosen, [groupId]: existing.filter((id) => id !== optionId) });
    } else if (single) {
      setChosen({ ...chosen, [groupId]: [optionId] });
    } else if (existing.length >= maxSelect) {
      setProblem(`You can choose at most ${maxSelect} here.`);
    } else {
      setChosen({ ...chosen, [groupId]: [...existing, optionId] });
    }
  }

  function submit() {
    for (const group of item.modifier_groups) {
      const count = (chosen[group.id] ?? []).length;
      const minimum = Math.max(group.min_select, group.is_required ? 1 : 0);
      if (count < minimum) {
        setProblem(`Choose at least ${minimum} for ${group.name}.`);
        return;
      }
    }
    const optionIds = Object.values(chosen).flat();
    const optionNames = item.modifier_groups.flatMap((g) =>
      g.options.filter((o) => optionIds.includes(o.id)).map((o) => o.name),
    );
    onAdd({ menu_item_id: item.id, name: item.name, quantity, option_ids: optionIds, optionNames });
  }

  return (
    <div className="fixed inset-0 z-20 flex items-end bg-black/40 p-0 sm:items-center sm:justify-center" role="dialog">
      <div className="max-h-[85vh] w-full overflow-y-auto rounded-t-2xl bg-white p-5 sm:max-w-md sm:rounded-2xl">
        <div className="flex items-start justify-between">
          <h3 className="text-lg font-semibold">{item.name}</h3>
          <button type="button" onClick={onClose} className="text-sm text-slate-500">Close</button>
        </div>
        {item.description && <p className="mt-1 text-sm text-slate-600">{item.description}</p>}
        <p className="mt-2 font-medium">₹{item.price}</p>

        {item.modifier_groups.map((group) => {
          const single = group.max_select === 1;
          return (
            <fieldset key={group.id} className="mt-4">
              <legend className="text-sm font-medium">
                {group.name}{" "}
                <span className="text-xs text-slate-500">
                  {group.is_required ? "required · " : ""}choose {group.min_select}–{group.max_select}
                </span>
              </legend>
              <div className="mt-2 space-y-2">
                {group.options.filter((o) => o.is_available).map((option) => (
                  <label key={option.id} className="flex items-center justify-between gap-2 text-sm">
                    <span className="flex items-center gap-2">
                      <input
                        type={single ? "radio" : "checkbox"}
                        name={group.id}
                        checked={(chosen[group.id] ?? []).includes(option.id)}
                        onChange={() => toggle(group.id, option.id, group.max_select, single)}
                      />
                      {option.name}
                    </span>
                    {Number(option.extra_price) > 0 && <span className="text-slate-600">+₹{option.extra_price}</span>}
                  </label>
                ))}
              </div>
            </fieldset>
          );
        })}

        <div className="mt-5 flex items-center gap-3">
          <label className="flex items-center gap-2 text-sm">
            Quantity
            <select className="rounded-md border border-slate-300 px-2 py-1" value={quantity} onChange={(e) => setQuantity(Number(e.target.value))}>
              {Array.from({ length: 20 }, (_, i) => i + 1).map((n) => (
                <option key={n} value={n}>{n}</option>
              ))}
            </select>
          </label>
          <Button onClick={submit} disabled={!item.is_available} className="flex-1">
            {item.is_available ? "Add to cart" : "Sold out"}
          </Button>
        </div>
        {problem && <p className="mt-3 text-sm text-red-700">{problem}</p>}
      </div>
    </div>
  );
}

export function CustomerShell({ children, right }: { children: ReactNode; right?: ReactNode }) {
  return (
    <div className="min-h-screen bg-slate-50">
      <header className="sticky top-0 z-10 flex items-center justify-between border-b border-slate-200 bg-white px-4 py-3">
        <span className="text-sm font-semibold text-slate-700">Menu</span>
        {right}
      </header>
      <main className="mx-auto max-w-xl p-4">{children}</main>
    </div>
  );
}
