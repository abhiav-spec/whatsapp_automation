// Page addresses. Those of both portals are in packages/features.
import { createRoutes, page } from "@whatsapp/features/portal";
import { LoginPage } from "../pages/LoginPage";
import { MENU } from "./menu";

export const routes = createRoutes({
  menu: MENU,
  login: [
    { path: "/login", element: <LoginPage /> },
    page("/login/code", "EnterCodePage", () => import("../pages/EnterCodePage")),
    page("/login/set-up", "SetUpCodePage", () => import("../pages/SetUpCodePage")),
  ],
  pages: [
    page("/approvals", "ApprovalsPage", () => import("../pages/ApprovalsPage")),
    page("/auto-replies", "AutoRepliesPage", () => import("../pages/AutoRepliesPage")),
    page("/staff", "StaffPage", () => import("../pages/StaffPage")),
    page("/staff/:id", "StaffActivityPage", () => import("../pages/StaffActivityPage")),
    page("/alerts", "AlertsPage", () => import("../pages/AlertsPage")),
    page("/settings", "WhatsappSettingsPage", () => import("../pages/WhatsappSettingsPage")),
  ],
});
