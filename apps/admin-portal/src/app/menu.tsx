// The pages in the menu, in the order of the design.
import type { Schemas } from "@whatsapp/api-client";
import type { ReactNode } from "react";

type Item = {
  text: string;
  path: string;
  icon: ReactNode;
  count?: (numbers: Schemas["DashboardDto"]) => number | null | undefined; // waits for somebody
};

export const MENU: Item[] = [
  { text: "Dashboard", path: "/", icon: <path d="M3 9.5L10 4l7 5.5V16a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1zM8 17v-5h4v5" /> },
  { text: "Customers", path: "/customers", icon: <path d="M11 7a3 3 0 1 1-6 0 3 3 0 0 1 6 0M2.5 16c.6-3 2.7-4.5 5.5-4.5s4.9 1.5 5.5 4.5M13 4.5a3 3 0 0 1 0 5M15 12c1.4.6 2.2 2 2.5 4" /> },
  { text: "Campaigns", path: "/campaigns", icon: <path d="M4 8v4h2.5l7 4V4l-7 4zM16.5 8v4" /> },
  { text: "Approvals", path: "/approvals", icon: <path d="M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0M7 10.2l2.2 2.2L13.2 8" />, count: (n) => n.campaigns.pending_approval },
  { text: "Templates", path: "/templates", icon: <path d="M6 3h8a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2zM7 7h6M7 10h6M7 13h3" /> },
  { text: "Automatic replies", path: "/auto-replies", icon: <path d="M4 4h12a1 1 0 0 1 1 1v8a1 1 0 0 1-1 1H9l-4 3v-3H4a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1zM7 9h6" /> },
  { text: "Follow-ups", path: "/follow-ups", icon: <path d="M5 3h2.5l1.5 4-2 1.5a9 9 0 0 0 4.5 4.5L13 11l4 1.5V15a2 2 0 0 1-2 2A12 12 0 0 1 3 5a2 2 0 0 1 2-2z" />, count: (n) => n.open_follow_ups },
  { text: "Staff", path: "/staff", icon: <path d="M13.2 7a3.2 3.2 0 1 1-6.4 0 3.2 3.2 0 0 1 6.4 0M4 17c.6-3.5 2.9-5 6-5s5.4 1.5 6 5" /> },
  { text: "Alerts", path: "/alerts", icon: <path d="M10 3.5L17.5 16h-15zM10 8.5v3.5M10 14v.01" />, count: (n) => n.open_alerts },
  { text: "WhatsApp settings", path: "/settings", icon: <path d="M3 6h7M14 6h3M3 14h3M10 14h7M14 6a2 2 0 1 1-4 0 2 2 0 0 1 4 0M10 14a2 2 0 1 1-4 0 2 2 0 0 1 4 0" /> },
];
