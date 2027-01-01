// Starts the portal.
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { createBrowserRouter } from "react-router";
import { Providers } from "./app/providers";
import { routes } from "./app/router";
import "./index.css";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <Providers router={createBrowserRouter(routes)} />
  </StrictMode>,
);
