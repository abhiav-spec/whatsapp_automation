// Tests of both portals and their shared code. Run them with: npm test
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react()],
  test: {
    environment: "jsdom",
    include: ["{apps,packages}/**/*.test.{ts,tsx}"],
    setupFiles: "./vitest.setup.ts",
    restoreMocks: true,
  },
});
