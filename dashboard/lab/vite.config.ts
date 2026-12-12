/// <reference types="vitest" />
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The Lab is served by the Cubby server at /lab (cubby_serve/lab.py, order 0133). `npm run dev` proxies the server's
// routes to a local one on 8765; the page imports the brand's tokens from dashboard/brand, one folder up.
const SERVER = "http://127.0.0.1:8765";

export default defineConfig({
  base: "/lab/",
  plugins: [react()],
  server: {
    fs: { allow: [".."] },
    proxy: { "/lab/api": SERVER, "/brand": SERVER, "/auth": SERVER },
  },
  build: { outDir: "dist", assetsInlineLimit: 0, emptyOutDir: true },
  test: { environment: "node", include: ["src/**/*.test.ts"] },
});
