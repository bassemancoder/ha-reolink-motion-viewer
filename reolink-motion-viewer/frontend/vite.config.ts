import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Relative base so all asset URLs work behind Home Assistant's dynamic ingress path.
// Build output goes straight into the add-on's pre-built `web/` folder.
export default defineConfig({
  plugins: [react()],
  base: "./",
  build: {
    outDir: "../web",
    emptyOutDir: true,
  },
  server: {
    proxy: {
      "/api": "http://127.0.0.1:8099",
    },
  },
});
