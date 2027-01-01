// Page addresses.
import { ProtectedRoute } from "@whatsapp/features";
import type { RouteObject } from "react-router";
import { ChangePasswordPage } from "../pages/ChangePasswordPage";
import { DashboardPage } from "../pages/DashboardPage";
import { EnterCodePage } from "../pages/EnterCodePage";
import { LoginPage } from "../pages/LoginPage";
import { NotBuiltPage } from "../pages/NotBuiltPage";
import { NotFoundPage } from "../pages/NotFoundPage";
import { SetUpCodePage } from "../pages/SetUpCodePage";
import { Layout } from "./layout";
import { MENU } from "./menu";

export const routes: RouteObject[] = [
  {
    element: <ProtectedRoute for="visitors" />,
    children: [
      { path: "/login", element: <LoginPage /> },
      { path: "/login/code", element: <EnterCodePage /> },
      { path: "/login/set-up", element: <SetUpCodePage /> },
    ],
  },
  {
    element: <ProtectedRoute for="everybody_logged_in" />,
    children: [{ path: "/change-password", element: <ChangePasswordPage /> }],
  },
  {
    element: <ProtectedRoute for="ready_users" />,
    children: [
      {
        element: <Layout />,
        children: [
          { path: "/", element: <DashboardPage /> },
          // Each of these goes away when its page is ready.
          ...MENU.slice(1).map(({ path, text }) => ({ path, element: <NotBuiltPage key={path} title={text} /> })),
          { path: "*", element: <NotFoundPage /> },
        ],
      },
    ],
  },
];
