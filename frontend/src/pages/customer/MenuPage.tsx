import BrandLogo from "../../components/BrandLogo";
import type { PublicBranding } from "../../types/api";
import { useEffect, useMemo, useState, type ReactNode } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { customerApi } from "../../services/customer";
import { errorMessage } from "../../services/errors";
import { useCart } from "../../app/cart";
import { ErrorBanner } from "../../components/Form";
import type { PublicItem, PublicMenu } from "../../types/api";

export default function MenuPage() {
  const { token = "" } = useParams();
  const [searchParams] = useSearchParams();
  const tableToken = searchParams.get("t") ?? localStorage.getItem(`rs_table_${token}`);
  useEffect(() => {
    if (searchParams.get("t")) localStorage.setItem(`rs_table_${token}`, searchParams.get("t") as string);
  }, [searchParams, token]);
  const cartLink = `/r/${token}/cart${tableToken ? `?t=${encodeURIComponent(tableToken)}` : ""}`;
  const [menu, setMenu] = useState<PublicMenu | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  // Opens the menu list directly when the address ends in /menu (for example, from Order more).
  const [menuView, setMenuView] = useState(() => window.location.pathname.endsWith("/menu"));
  const [activeCat, setActiveCat] = useState<string | null>(null);
  const openMenu = (categoryId: string | null) => {
    setActiveCat(categoryId);
    setMenuView(true);
    window.scrollTo(0, 0);
  };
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

  const look: BrandLook | undefined = menu
    ? {
        background: menu.restaurant.branding.background,
        logoUrl: menu.restaurant.branding.logo_url ?? undefined,
        backgroundUrl: menu.restaurant.branding.background_image_url ?? undefined,
        primary: menu.restaurant.branding.primary,
        primaryText: menu.restaurant.branding.primary_text,
        title: menu.restaurant.branding.title,
        subtitle: menu.restaurant.branding.subtitle,
        category: menu.restaurant.branding.category,
        price_style: menu.restaurant.branding.price_style,
      }
    : undefined;

  if (error) return <CustomerShell><ErrorBanner message={error} /></CustomerShell>;
  if (!menu) return <CustomerShell><p className="text-slate-600">Loading menu…</p></CustomerShell>;

  return (
    <CustomerShell
      look={look}
      right={
        menuView ? null : (
          <Link to={cartLink} className="rounded-md bg-slate-900 px-3 py-1 text-sm text-white">
            Cart ({cart.count})
          </Link>
        )
      }
    >
      {!menuView && (
        <>
      <section id="top" className="relative overflow-hidden rounded-3xl p-6 text-white md:p-10" style={{ background: look?.primary ?? "#287653" }}>
        {look?.backgroundUrl && <img src={look.backgroundUrl} alt="" className="absolute inset-0 h-full w-full object-cover opacity-40" />}
        <div className="relative flex flex-col items-center text-center">
          <BrandLogo src={look?.logoUrl} name={menu.restaurant.name} size={72} />
          <h1 className="mt-3 text-xl font-semibold md:text-3xl">{menu.restaurant.name}</h1>
          <p className="mt-2 text-sm opacity-90 md:text-base">{menu.restaurant.description || "Good food, good mood!"}</p>
        </div>
      </section>

      {!menu.restaurant.accepting_orders && (
        <p className="mt-4 rounded-md bg-amber-50 p-3 text-sm text-amber-900">
          This restaurant is not taking orders right now. You can still browse the menu.
        </p>
      )}

      <div className="relative -mt-6 mx-4 flex items-center rounded-full border border-[#E8EBE9] bg-white px-4 py-3 shadow-md md:mx-auto md:max-w-xl">
        <svg aria-hidden="true" viewBox="0 0 24 24" className="mr-2 h-5 w-5 flex-none text-[#858B87]" fill="none" stroke="currentColor" strokeWidth="2">
          <circle cx="11" cy="11" r="7" />
          <path d="m20 20-3.5-3.5" />
        </svg>
        <input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search the menu…"
          aria-label="Search the menu"
          className="w-full bg-transparent text-[#252B29] placeholder:text-[#858B87] focus:outline-none"
        />
      </div>

      <div className="mt-6">
        <div className="mb-3 flex items-center justify-between"><h2 className="text-base font-semibold text-[#252B29]">Our categories</h2><button type="button" onClick={() => openMenu(null)} className="text-sm font-medium text-[#287653]">See all →</button></div>
        <div className="flex gap-4 overflow-x-auto pb-2 md:grid md:grid-cols-4 md:overflow-visible lg:grid-cols-6">
          {filtered.map((category) => {
            const photo = category.items.find((i) => (i as { image_url?: string | null }).image_url) as
              | { image_url?: string | null }
              | undefined;
            return (
              <button type="button" key={category.id} onClick={() => openMenu(category.id)} className="flex w-20 flex-none flex-col items-center gap-2 text-center">
                <span className="flex h-16 w-16 items-center justify-center overflow-hidden rounded-full bg-[#E8F2EC] md:h-20 md:w-20">
                  {photo?.image_url ? (
                    <img src={photo.image_url} alt="" className="h-full w-full object-cover" />
                  ) : (
                    <span className="text-xl font-semibold text-[#287653]">{category.name.charAt(0)}</span>
                  )}
                </span>
                <span className="text-xs font-medium text-[#252B29] md:text-sm">{category.name}</span>
              </button>
            );
          })}
        </div>
      </div>

      <div className="mt-6 flex items-center justify-between rounded-2xl bg-[#E8F2EC] p-5 md:p-8">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wide text-[#287653]">Today&apos;s special</p>
          <p className="mt-1 text-lg font-semibold text-[#252B29] md:text-2xl">Ask the staff for the chef&apos;s pick</p>
        </div>
        {filtered[0] && (
          <button type="button" onClick={() => openMenu(filtered[0].id)} className="flex-none rounded-full bg-[#287653] px-4 py-2 text-sm font-semibold text-white">Explore</button>
        )}
      </div>

        </>
      )}

      {menuView && (
        <>
          <div className="flex items-center justify-between py-2">
            <button type="button" aria-label="Back to home" onClick={() => setMenuView(false)} className="flex h-10 w-10 items-center justify-center rounded-full text-[#252B29]">
              <svg aria-hidden="true" viewBox="0 0 24 24" className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth="2"><path d="M15 18l-6-6 6-6" /></svg>
            </button>
            <h1 className="text-lg font-semibold text-[#252B29]">Our menu</h1>
            <Link to={cartLink} aria-label="Cart" className="relative flex h-10 w-10 items-center justify-center text-[#252B29]">
              <svg aria-hidden="true" viewBox="0 0 24 24" className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth="2"><path d="M3 4h2l2.4 11.2a1 1 0 0 0 1 .8h8.9a1 1 0 0 0 1-.8L20 8H7" /><circle cx="10" cy="20" r="1.5" /><circle cx="17" cy="20" r="1.5" /></svg>
              {cart.count > 0 && (
                <span className="absolute -right-1 -top-1 flex h-5 min-w-5 items-center justify-center rounded-full bg-red-600 px-1 text-xs text-white">{cart.count}</span>
              )}
            </Link>
          </div>

          <div className="-mx-4 mt-3 flex gap-2 overflow-x-auto px-4 pb-2 md:mx-0 md:px-0">
            <button
              type="button"
              onClick={() => setActiveCat(null)}
              className={`flex-none rounded-full px-4 py-2 text-sm font-medium ${activeCat === null ? "bg-[#287653] text-white" : "border border-[#E8EBE9] bg-white text-[#252B29]"}`}
            >
              All
            </button>
            {filtered.map((category) => (
              <button
                key={category.id}
                type="button"
                onClick={() => setActiveCat(category.id)}
                className={`flex-none rounded-full px-4 py-2 text-sm font-medium ${activeCat === category.id ? "bg-[#287653] text-white" : "border border-[#E8EBE9] bg-white text-[#252B29]"}`}
              >
                {category.name}
              </button>
            ))}
          </div>

          <div className="mt-4 grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {filtered
              .filter((category) => activeCat === null || category.id === activeCat)
              .flatMap((category) => category.items)
              .map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setSelected(item)}
                  className="flex w-full items-center gap-3 rounded-2xl bg-white p-3 text-left shadow-sm"
                >
                  <span className="flex h-24 w-24 flex-none items-center justify-center overflow-hidden rounded-xl bg-[#E8F2EC]">
                    {(item as { image_url?: string | null }).image_url && (
                      <img src={(item as { image_url?: string | null }).image_url as string} alt="" className="h-full w-full object-cover" />
                    )}
                  </span>
                  <span className="min-w-0 flex-1">
                    <span className="block font-semibold text-[#252B29]">{item.name}</span>
                    {item.description && <span className="mt-1 line-clamp-2 block text-sm text-[#5F6663]">{item.description}</span>}
                    <span className="mt-2 block font-semibold" style={{ color: look?.primary ?? "#287653" }}>{formatPrice(item.price, look?.price_style)}</span>
                    {!item.is_available && <span className="block text-xs text-red-700">Sold out</span>}
                  </span>
                  <span aria-hidden="true" className="flex h-10 w-10 flex-none items-center justify-center rounded-full text-2xl text-white" style={{ background: look?.primary ?? "#287653" }}>+</span>
                </button>
              ))}
          </div>
          {filtered.length === 0 && <p className="mt-4 text-sm text-[#858B87]">No dishes match your search.</p>}
        </>
      )}

      <nav className="fixed inset-x-0 bottom-0 z-20 border-t border-[#E8EBE9] bg-white print:hidden">
        <div className="mx-auto flex max-w-5xl justify-around py-2 text-xs font-medium text-[#252B29]">
          <button type="button" onClick={() => { setMenuView(false); window.scrollTo(0, 0); }} className="flex flex-col items-center gap-1 px-6 py-1 text-[#287653]">Home</button>
          <Link to={`/r/${token}/session`} className="flex flex-col items-center gap-1 px-6 py-1">Orders</Link>
          <Link to={cartLink} className="flex flex-col items-center gap-1 px-6 py-1">Cart ({cart.count})</Link>
        </div>
      </nav>

      {selected && (
        <ItemSheet
          look={look}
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
  look,
}: {
  item: PublicItem;
  onClose: () => void;
  onAdd: (line: { menu_item_id: string; name: string; quantity: number; option_ids: string[]; optionNames: string[]; unitPrice: number }) => void;
  look?: BrandLook;
}) {
  const [quantity, setQuantity] = useState(1);
  const [chosen, setChosen] = useState<Record<string, string[]>>({});
  const [problem, setProblem] = useState<string | null>(null);
  const image = (item as { image_url?: string | null }).image_url;
  const primary = look?.primary ?? "#287653";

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

  const chosenIds = Object.values(chosen).flat();
  const extrasTotal = item.modifier_groups
    .flatMap((g) => g.options)
    .filter((o) => chosenIds.includes(o.id))
    .reduce((sum, o) => sum + Number(o.extra_price), 0);
  const total = (Number(item.price) + extrasTotal) * quantity;

  function submit() {
    for (const group of item.modifier_groups) {
      const count = (chosen[group.id] ?? []).length;
      const minimum = Math.max(group.min_select, group.is_required ? 1 : 0);
      if (count < minimum) {
        setProblem(`Choose at least ${minimum} for ${group.name}.`);
        return;
      }
    }
    const optionNames = item.modifier_groups.flatMap((g) =>
      g.options.filter((o) => chosenIds.includes(o.id)).map((o) => o.name),
    );
    onAdd({ menu_item_id: item.id, name: item.name, quantity, option_ids: chosenIds, optionNames, unitPrice: Number(item.price) + extrasTotal });
  }

  return (
    <div className="fixed inset-0 z-30 overflow-y-auto bg-[#F5F6F5]" role="dialog" aria-label={item.name}>
      <div className="relative">
        <div className="h-72 w-full overflow-hidden bg-[#E8F2EC] md:h-96">
          {image && <img src={image} alt="" className="h-full w-full object-cover" />}
        </div>
        <button
          type="button"
          onClick={onClose}
          aria-label="Back to menu"
          className="absolute left-4 top-4 flex h-10 w-10 items-center justify-center rounded-full bg-white text-[#252B29] shadow"
        >
          <svg aria-hidden="true" viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2"><path d="M15 18l-6-6 6-6" /></svg>
        </button>
      </div>

      <div className="relative -mt-6 mx-auto max-w-2xl rounded-t-3xl bg-white p-6 pb-32">
        <h2 className="text-2xl font-semibold text-[#252B29]">{item.name}</h2>
        <p className="mt-1 text-xl font-semibold" style={{ color: primary }}>₹{item.price}</p>
        {item.description && <p className="mt-2 text-sm text-[#5F6663]">{item.description}</p>}
        {!item.is_available && <p className="mt-2 text-sm text-red-700">This dish is sold out right now.</p>}

        {item.modifier_groups.length > 0 && (
          <h3 className="mt-6 text-base font-semibold text-[#252B29]">Customise your dish</h3>
        )}
        {item.modifier_groups.map((group) => {
          const single = group.max_select === 1;
          return (
            <fieldset key={group.id} className="mt-4">
              <legend className="text-sm font-medium text-[#252B29]">
                {group.name}{" "}
                <span className="text-xs text-[#858B87]">
                  {group.is_required ? "required · " : ""}choose {group.min_select}–{group.max_select}
                </span>
              </legend>
              <div className="mt-2 space-y-2">
                {group.options.filter((o) => o.is_available).map((option) => (
                  <label key={option.id} className="flex items-center justify-between gap-3 rounded-xl border border-[#E8EBE9] bg-white px-4 py-3 text-sm">
                    <span className="flex items-center gap-3">
                      <input
                        type={single ? "radio" : "checkbox"}
                        name={group.id}
                        checked={(chosen[group.id] ?? []).includes(option.id)}
                        onChange={() => toggle(group.id, option.id, group.max_select, single)}
                        className="h-4 w-4 accent-[#287653]"
                      />
                      {option.name}
                    </span>
                    {Number(option.extra_price) > 0 && <span className="text-[#5F6663]">+₹{option.extra_price}</span>}
                  </label>
                ))}
              </div>
            </fieldset>
          );
        })}

        <div className="mt-6 flex items-center justify-between">
          <span className="font-semibold text-[#252B29]">Quantity</span>
          <div className="flex items-center gap-4">
            <button
              type="button"
              aria-label="Fewer"
              disabled={quantity <= 1}
              onClick={() => setQuantity((q) => Math.max(1, q - 1))}
              className="flex h-10 w-10 items-center justify-center rounded-full border border-[#E8EBE9] text-xl text-[#252B29] disabled:opacity-40"
            >
              −
            </button>
            <span className="w-6 text-center text-lg font-semibold text-[#252B29]">{quantity}</span>
            <button
              type="button"
              aria-label="More"
              disabled={quantity >= 20}
              onClick={() => setQuantity((q) => Math.min(20, q + 1))}
              className="flex h-10 w-10 items-center justify-center rounded-full border border-[#E8EBE9] text-xl text-[#252B29] disabled:opacity-40"
            >
              +
            </button>
          </div>
        </div>
        {problem && <p className="mt-4 text-sm text-red-700">{problem}</p>}
      </div>

      <div className="fixed inset-x-0 bottom-0 border-t border-[#E8EBE9] bg-white p-4">
        <button
          type="button"
          onClick={submit}
          disabled={!item.is_available}
          className="mx-auto block w-full max-w-2xl rounded-full py-4 text-base font-semibold text-white disabled:opacity-40"
          style={{ background: primary }}
        >
          {item.is_available ? `Add to cart • ₹${total.toFixed(2)}` : "Sold out"}
        </button>
      </div>
    </div>
  );
}

export function CustomerShell({ children, right, look }: { children: ReactNode; right?: ReactNode; look?: BrandLook }) {
  const bg = look?.background ?? "#F5F6F5";
  const ink = look?.title ?? "#0F172A";
  return (
    <div className="min-h-screen" style={{ backgroundColor: bg, color: ink, backgroundImage: look?.backgroundUrl ? `url(${look.backgroundUrl})` : undefined, backgroundSize: "cover", backgroundAttachment: "fixed" }}>
      <header className="sticky top-0 z-10 flex items-center justify-between border-b border-slate-200 px-4 py-3" style={{ backgroundColor: "#FFFFFF", color: ink }}>
        <span className="text-sm font-semibold">Menu</span>
        {right}
      </header>
      <main className="mx-auto w-full max-w-5xl px-4 pb-28 pt-4 md:px-8">{children}</main>
    </div>
  );
}

export interface BrandLook {
  logoUrl?: string;
  backgroundUrl?: string;
  background: string;
  primary: string;
  primaryText: string;
  title: string;
  subtitle: string;
  category: string;
  price_style: "FULL" | "SHORT";
}

export function formatPrice(price: string, style: "FULL" | "SHORT" | undefined): string {
  return style === "SHORT" ? `₹${Math.round(Number(price))}` : `₹${price}`;
}

/** The restaurant's look, for any guest page (cart, session, bill). */
export function lookFromBranding(branding: PublicBranding): BrandLook {
  return {
    background: branding.background,
    primary: branding.primary,
    primaryText: branding.primary_text,
    title: branding.title,
    subtitle: branding.subtitle,
    category: branding.category,
    price_style: branding.price_style,
    logoUrl: branding.logo_url ?? undefined,
    backgroundUrl: branding.background_image_url ?? undefined,
  } as BrandLook;
}
