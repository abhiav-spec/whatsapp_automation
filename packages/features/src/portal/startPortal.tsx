import type { Portal } from "@whatsapp/api-client";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { createBrowserRouter, type RouteObject } from "react-router";
import { Providers } from "./Providers";

export function startPortal(portal: Portal, routes: RouteObject[]): void {
  createRoot(document.getElementById("root")!).render(
    <StrictMode>
      <Providers portal={portal} router={createBrowserRouter(routes)} />
    </StrictMode>,
  );
}
