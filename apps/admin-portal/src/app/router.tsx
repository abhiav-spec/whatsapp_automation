// Page addresses. Each page is loaded when it is opened for the first time.
import { ProtectedRoute } from "@whatsapp/features";
import { Loading } from "@whatsapp/ui";
import type { ComponentType } from "react";
import type { RouteObject } from "react-router";
import { DashboardPage } from "../pages/DashboardPage";
import { ErrorPage } from "../pages/ErrorPage";
import { LoginPage } from "../pages/LoginPage";
import { NotFoundPage } from "../pages/NotFoundPage";
import { Layout } from "./layout";

function page<Name extends string>(path: string, name: Name, load: () => Promise<Record<Name, ComponentType>>): RouteObject {
  return { path, lazy: async () => ({ Component: (await load())[name] }) };
}

export const routes: RouteObject[] = [
  {
    ErrorBoundary: ErrorPage,
    HydrateFallback: Loading,
    children: [
      {
        element: <ProtectedRoute for="visitors" />,
        children: [
          { path: "/login", element: <LoginPage /> },
          page("/login/code", "EnterCodePage", () => import("../pages/EnterCodePage")),
          page("/login/set-up", "SetUpCodePage", () => import("../pages/SetUpCodePage")),
        ],
      },
      {
        element: <ProtectedRoute for="everybody_logged_in" />,
        children: [page("/change-password", "ChangePasswordPage", () => import("../pages/ChangePasswordPage"))],
      },
      {
        element: <ProtectedRoute for="ready_users" />,
        children: [
          {
            element: <Layout />,
            children: [
              { path: "/", element: <DashboardPage /> },
              page("/customers", "ContactsPage", () => import("../pages/ContactsPage")),
              page("/customers/upload", "ImportContactsPage", () => import("../pages/ImportContactsPage")),
              page("/customers/:id", "ContactDetailPage", () => import("../pages/ContactDetailPage")),
              page("/campaigns", "CampaignsPage", () => import("../pages/CampaignsPage")),
              page("/campaigns/new", "CreateCampaignPage", () => import("../pages/CreateCampaignPage")),
              page("/campaigns/:id", "CampaignDetailPage", () => import("../pages/CampaignDetailPage")),
              page("/campaigns/:id/report", "CampaignReportPage", () => import("../pages/CampaignReportPage")),
              page("/approvals", "ApprovalsPage", () => import("../pages/ApprovalsPage")),
              page("/templates", "TemplatesPage", () => import("../pages/TemplatesPage")),
              page("/auto-replies", "AutoRepliesPage", () => import("../pages/AutoRepliesPage")),
              page("/follow-ups", "FollowUpsPage", () => import("../pages/FollowUpsPage")),
              page("/staff", "StaffPage", () => import("../pages/StaffPage")),
              page("/staff/:id", "StaffActivityPage", () => import("../pages/StaffActivityPage")),
              page("/alerts", "AlertsPage", () => import("../pages/AlertsPage")),
              page("/settings", "WhatsappSettingsPage", () => import("../pages/WhatsappSettingsPage")),
              { path: "*", element: <NotFoundPage /> },
            ],
          },
        ],
      },
    ],
  },
];
