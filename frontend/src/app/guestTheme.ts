/**
 * Guest design system. The standard look is the forest-green design from the reference screens.
 * A restaurant can override the brand values (colours, background, hero and promo images, logo).
 * Nothing else changes, so every guest screen looks the same apart from the restaurant's own brand.
 */
export const DEFAULT_GUEST_THEME = {
  primary: "#287653",
  primaryDark: "#205E43",
  soft: "#E8F2EC",
  background: "#F5F6F5",
  surface: "#FFFFFF",
  text: "#252B29",
  muted: "#858B87",
  border: "#E8EBE9",
  error: "#B42318",
} as const;

export type GuestTheme = { [K in keyof typeof DEFAULT_GUEST_THEME]: string };

interface BrandInput {
  primary?: string | null;
  background?: string | null;
  title?: string | null;
  subtitle?: string | null;
}

/** The theme for one restaurant: the standard values, with any restaurant overrides applied. */
export function guestTheme(brand?: BrandInput | null): GuestTheme {
  return {
    ...DEFAULT_GUEST_THEME,
    primary: brand?.primary || DEFAULT_GUEST_THEME.primary,
    background: brand?.background || DEFAULT_GUEST_THEME.background,
    text: brand?.title || DEFAULT_GUEST_THEME.text,
    muted: brand?.subtitle || DEFAULT_GUEST_THEME.muted,
  };
}
