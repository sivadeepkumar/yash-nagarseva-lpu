import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

// The landing page is built into ../frontend/landing and served by FastAPI at "/".
// In dev, everything except the landing page is proxied to the API on :8000.
const api = "http://localhost:8000";

export default defineConfig({
  base: "/landing/",
  plugins: [react(), tailwindcss()],
  build: {
    outDir: "../frontend/landing",
    emptyOutDir: true,
    chunkSizeWarningLimit: 1400,
  },
  server: {
    port: 5173,
    proxy: Object.fromEntries(
      ["/api", "/assets", "/verify", "/report", "/track", "/staff", "/admin", "/central"].map((p) => [p, api]),
    ),
  },
});
