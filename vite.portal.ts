// The same settings for both portals. Only the port is different.
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const API = "http://localhost:8000";

export function portalConfig(port: number) {
  // The backend accepts logins only from these addresses. See ADMIN_PORTAL_ORIGIN and STAFF_PORTAL_ORIGIN in apps/api.
  const server = { port, strictPort: true, proxy: { "/api": API } };
  return defineConfig({ plugins: [react(), tailwindcss()], server, preview: server });
}
