import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const API = "http://localhost:8000";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // The backend accepts logins only from this address. See ADMIN_PORTAL_ORIGIN in apps/api.
  server: { port: 5173, strictPort: true, proxy: { "/api": API } },
  preview: { port: 5173, strictPort: true, proxy: { "/api": API } },
});
