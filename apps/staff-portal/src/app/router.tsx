// Page addresses. All pages except the login are in packages/features.
import { createRoutes } from "@whatsapp/features/portal";
import { LoginPage } from "../pages/LoginPage";
import { MENU } from "./menu";

export const routes = createRoutes({ menu: MENU, login: [{ path: "/login", element: <LoginPage /> }] });
