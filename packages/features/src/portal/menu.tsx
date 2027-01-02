// The pages that both portals have in the menu.
import type { Schemas } from "@whatsapp/api-client";
import type { ReactNode } from "react";

export type MenuItem = {
  text: string;
  path: string;
  icon: ReactNode;
  count?: (numbers: Schemas["DashboardDto"]) => number | null | undefined; // waits for somebody
};

export const SHARED_MENU = {
  dashboard: { text: "Dashboard", path: "/", icon: <path d="M3 9.5L10 4l7 5.5V16a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1zM8 17v-5h4v5" /> },
  customers: { text: "Customers", path: "/customers", icon: <path d="M11 7a3 3 0 1 1-6 0 3 3 0 0 1 6 0M2.5 16c.6-3 2.7-4.5 5.5-4.5s4.9 1.5 5.5 4.5M13 4.5a3 3 0 0 1 0 5M15 12c1.4.6 2.2 2 2.5 4" /> },
  campaigns: { text: "Campaigns", path: "/campaigns", icon: <path d="M4 8v4h2.5l7 4V4l-7 4zM16.5 8v4" /> },
  templates: { text: "Templates", path: "/templates", icon: <path d="M6 3h8a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2zM7 7h6M7 10h6M7 13h3" /> },
  followUps: { text: "Follow-ups", path: "/follow-ups", icon: <path d="M5 3h2.5l1.5 4-2 1.5a9 9 0 0 0 4.5 4.5L13 11l4 1.5V15a2 2 0 0 1-2 2A12 12 0 0 1 3 5a2 2 0 0 1 2-2z" />, count: (n) => n.open_follow_ups },
} satisfies Record<string, MenuItem>;
