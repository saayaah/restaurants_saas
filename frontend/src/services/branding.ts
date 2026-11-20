import { api } from "./api";

export interface Branding {
  template: "CLASSIC" | "MODERN";
  dark_mode: "LIGHT" | "DARK" | "SYSTEM";
  price_style: "FULL" | "SHORT";
  primary: string;
  title: string;
  subtitle: string;
  category: string;
  setup_done: boolean;
  frame_background: string;
  frame_text: string;
  frame_accent: string;
  frame_style: "CLASSIC" | "ROUNDED" | "DOUBLE" | "RIBBON" | "CORNERS";
  frame_font: "SANS" | "SERIF";
  header_size: "SMALL" | "MEDIUM" | "LARGE";
  header_text: string;
  footer_text: string;
  platform_footer?: string;
  logo_id?: string;
  background_id?: string;
}

export const brandingApi = {
  async get(): Promise<Branding> {
    return (await api.get<Branding>("/restaurant/branding/")).data;
  },
  async update(body: Partial<Branding>): Promise<Branding> {
    return (await api.patch<Branding>("/restaurant/branding/", body)).data;
  },
};
