import { api } from "./api";

export const imagesApi = {
  /** Upload a logo, a background, or a dish photo (with its dish id). Returns the picture's id and address. */
  upload: async (kind: "LOGO" | "BACKGROUND" | "ITEM", file: File, itemId?: string): Promise<{ id: string; url: string }> => {
    const form = new FormData();
    form.append("kind", kind);
    form.append("file", file);
    if (itemId) form.append("item_id", itemId);
    return (await api.post("/restaurant/images/", form, { headers: { "Content-Type": "multipart/form-data" } })).data;
  },
};
