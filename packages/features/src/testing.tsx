// A pretend backend for the tests of the whole portal.
import type { Portal, Schemas, Session } from "@whatsapp/api-client";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { createMemoryRouter, type RouteObject } from "react-router";
import { beforeEach, vi } from "vitest";
import { Providers } from "./portal/Providers";

export type Answer = { status?: number; body?: unknown };
export const session: Session = {
  user: { id: "1", name: "Asha Admin", email: "asha@example.com", role: "admin" },
  must_change_password: false,
  csrf_token: "csrf",
  access_token_seconds: 900,
};
export const none = { customers: 0, waiting: 0, sent: 0, delivered: 0, read: 0, failed: 0, skipped: 0, unknown: 0 };
export const dashboard: Schemas["DashboardDto"] = {
  since: "2027-01-01T00:00:00Z",
  messages: { ...none, customers: 1300, sent: 1200, delivered: 900, read: 300, failed: 98, unknown: 2 },
  campaigns: { pending_approval: 1, draft: 2 },
  recent_campaigns: [
    { id: "c1", name: "New year offer", status: "sending", created_by_name: "Ravi", created_at: "2027-01-01T00:00:00Z", totals: { ...none, customers: 420 } },
  ],
  customers: { total: 1248, with_consent: 986, opted_out: 74 },
  open_follow_ups: 3,
  sending_paused: false,
  open_alerts: 0,
};
export const error = (status: number, code: string, message: string): Answer => ({ status, body: { error: { code, message } } });
export const NOT_LOGGED_IN = error(401, "not_logged_in", "Please log in.");

/** Change the answers in a test: "GET /tags" is the method and the address. */
export let backend: Record<string, Answer | (() => Answer | Promise<Answer>)>;
export let sent: { call: string; body: unknown }[];
export const count = (call: string) => sent.filter((one) => one.call === call).length;

beforeEach(() => {
  sent = [];
  backend = { "GET /auth/me": NOT_LOGGED_IN, "POST /auth/refresh": NOT_LOGGED_IN, "GET /dashboard?days=30": { body: dashboard } };
  vi.stubGlobal("scrollTo", () => {});
  vi.stubGlobal("fetch", async (path: string, { method, body }: RequestInit) => {
    const call = `${method} ${path.replace("/api/v1", "")}`;
    sent.push({ call, body: typeof body === "string" ? JSON.parse(body) : body });
    const found = backend[call];
    if (!found) throw new Error(`The test has no answer for ${call}`);
    const { status = 200, body: answer } = typeof found === "function" ? await found() : found;
    return new Response(answer === undefined ? null : JSON.stringify(answer), { status });
  });
});

let portal: Portal;
let routes: RouteObject[];
/** Call it once at the top of a test file. */
export function testPortal(name: Portal, its: RouteObject[]) {
  portal = name;
  routes = its;
}

export function open(path = "/") {
  const router = createMemoryRouter(routes, { initialEntries: [path] });
  const { unmount } = render(<Providers portal={portal} router={router} />);
  return {
    unmount,
    user: userEvent.setup(),
    at: () => router.state.location.pathname + router.state.location.search,
  };
}
export const heading = (name: string) => screen.findByRole("heading", { level: 1, name });

export const page = (...items: unknown[]): Answer => ({ body: { items, total: items.length, page: 1, page_size: 25 } });
