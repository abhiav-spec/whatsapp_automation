// The pages in the menu, in the order of the design.
import { SHARED_MENU, type MenuItem } from "@whatsapp/features/portal";

const { dashboard, customers, campaigns, templates, followUps } = SHARED_MENU;

export const MENU: MenuItem[] = [
  dashboard,
  customers,
  campaigns,
  { text: "Approvals", path: "/approvals", icon: <path d="M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0M7 10.2l2.2 2.2L13.2 8" />, count: (n) => n.campaigns.pending_approval },
  templates,
  { text: "Automatic replies", path: "/auto-replies", icon: <path d="M4 4h12a1 1 0 0 1 1 1v8a1 1 0 0 1-1 1H9l-4 3v-3H4a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1zM7 9h6" /> },
  followUps,
  { text: "Staff", path: "/staff", icon: <path d="M13.2 7a3.2 3.2 0 1 1-6.4 0 3.2 3.2 0 0 1 6.4 0M4 17c.6-3.5 2.9-5 6-5s5.4 1.5 6 5" /> },
  { text: "Alerts", path: "/alerts", icon: <path d="M10 3.5L17.5 16h-15zM10 8.5v3.5M10 14v.01" />, count: (n) => n.open_alerts },
  { text: "WhatsApp settings", path: "/settings", icon: <path d="M3 6h7M14 6h3M3 14h3M10 14h7M14 6a2 2 0 1 1-4 0 2 2 0 0 1 4 0M10 14a2 2 0 1 1-4 0 2 2 0 0 1 4 0" /> },
];
