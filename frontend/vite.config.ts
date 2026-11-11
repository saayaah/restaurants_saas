import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In development, /api requests are forwarded to the Django backend so the
// browser sees a single origin and CORS is not needed for normal use.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8000",
        changeOrigin: false,
      },
      // Live kitchen and session updates (WebSocket).
      "/ws": {
        target: "ws://127.0.0.1:8000",
        ws: true,
        changeOrigin: false,
      },
    },
  },
});
