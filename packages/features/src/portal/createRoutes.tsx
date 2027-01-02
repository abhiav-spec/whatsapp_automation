// Page addresses of both portals. Each page is loaded when it is opened for the first time.
import { Loading } from "@whatsapp/ui";
import type { ComponentType } from "react";
import type { RouteObject } from "react-router";
import { ProtectedRoute } from "../auth/ProtectedRoute";
import { DashboardPage } from "../pages/DashboardPage";
import { ErrorPage } from "../pages/ErrorPage";
import { NotFoundPage } from "../pages/NotFoundPage";
import { Layout } from "./Layout";
import type { MenuItem } from "./menu";

export function page<Name extends string>(path: string, name: Name, load: () => Promise<Record<Name, ComponentType>>): RouteObject {
  return { path, lazy: async () => ({ Component: (await load())[name] }) };
}

type Parts = {
  menu: MenuItem[];
  login: RouteObject[];
  /** Pages that only this portal has. */
  pages?: RouteObject[];
};

export const createRoutes = ({ menu, login, pages = [] }: Parts): RouteObject[] => [
  {
    ErrorBoundary: ErrorPage,
    HydrateFallback: Loading,
    children: [
      { element: <ProtectedRoute for="visitors" />, children: login },
      {
        element: <ProtectedRoute for="everybody_logged_in" />,
        children: [page("/change-password", "ChangePasswordPage", () => import("../pages/ChangePasswordPage"))],
      },
      {
        element: <ProtectedRoute for="ready_users" />,
        children: [
          {
            element: <Layout menu={menu} />,
            children: [
              { path: "/", element: <DashboardPage /> },
              page("/customers", "ContactsPage", () => import("../pages/ContactsPage")),
              page("/customers/upload", "ImportContactsPage", () => import("../pages/ImportContactsPage")),
              page("/customers/:id", "ContactDetailPage", () => import("../pages/ContactDetailPage")),
              page("/campaigns", "CampaignsPage", () => import("../pages/CampaignsPage")),
              page("/campaigns/new", "CreateCampaignPage", () => import("../pages/CreateCampaignPage")),
              page("/campaigns/:id", "CampaignDetailPage", () => import("../pages/CampaignDetailPage")),
              page("/campaigns/:id/report", "CampaignReportPage", () => import("../pages/CampaignReportPage")),
              page("/templates", "TemplatesPage", () => import("../pages/TemplatesPage")),
              page("/follow-ups", "FollowUpsPage", () => import("../pages/FollowUpsPage")),
              ...pages,
              { path: "*", element: <NotFoundPage /> },
            ],
          },
        ],
      },
    ],
  },
];
