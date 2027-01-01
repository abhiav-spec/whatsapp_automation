// The whole portal with a pretend backend.
import type { Schemas, Session } from "@whatsapp/api-client";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { createMemoryRouter } from "react-router";
import { beforeEach, expect, it, vi } from "vitest";
import { Providers } from "./app/providers";
import { routes } from "./app/router";

type Answer = { status?: number; body?: unknown };
const session: Session = {
  user: { id: "1", name: "Asha Admin", email: "asha@example.com", role: "admin" },
  must_change_password: false,
  csrf_token: "csrf",
  access_token_seconds: 900,
};
const none = { customers: 0, waiting: 0, sent: 0, delivered: 0, read: 0, failed: 0, skipped: 0, unknown: 0 };
const dashboard: Schemas["DashboardDto"] = {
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
const error = (status: number, code: string, message: string): Answer => ({ status, body: { error: { code, message } } });
const NOT_LOGGED_IN = error(401, "not_logged_in", "Please log in.");

let backend: Record<string, Answer | (() => Answer)>;
let sent: { call: string; body: unknown }[];
const count = (call: string) => sent.filter((one) => one.call === call).length;

beforeEach(() => {
  sent = [];
  backend = { "GET /auth/me": NOT_LOGGED_IN, "POST /auth/refresh": NOT_LOGGED_IN, "GET /dashboard?days=30": { body: dashboard } };
  vi.stubGlobal("scrollTo", () => {});
  vi.stubGlobal("fetch", async (path: string, { method, body }: RequestInit) => {
    const call = `${method} ${path.replace("/api/v1", "")}`;
    sent.push({ call, body: body && JSON.parse(body as string) });
    const found = backend[call];
    if (!found) throw new Error(`The test has no answer for ${call}`);
    const { status = 200, body: answer } = typeof found === "function" ? found() : found;
    return new Response(answer === undefined ? null : JSON.stringify(answer), { status });
  });
});

function open(path = "/") {
  const router = createMemoryRouter(routes, { initialEntries: [path] });
  render(<Providers router={router} />);
  return { user: userEvent.setup(), at: () => router.state.location.pathname };
}
const heading = (name: string) => screen.findByRole("heading", { level: 1, name });

async function logIn(user: ReturnType<typeof userEvent.setup>) {
  await user.type(await screen.findByLabelText("Email"), " asha@example.com ");
  await user.type(screen.getByLabelText("Password"), "a long password");
  await user.click(screen.getByRole("button", { name: "Continue" }));
}

it("asks for a login, then the code, and opens the page that was wanted", async () => {
  backend["POST /auth/login"] = { body: { next: "enter_otp", session: null } };
  backend["POST /auth/otp/verify"] = { body: session };
  const { user, at } = open("/staff");
  await heading("Admin login");
  expect(at()).toBe("/login");
  await logIn(user);
  await heading("Enter your login code");
  await user.type(screen.getByLabelText("6-digit code"), "123456");
  await user.click(screen.getByRole("button", { name: "Log in" }));
  await heading("Staff");
  expect(at()).toBe("/staff");
  expect(sent.find(({ call }) => call === "POST /auth/login")?.body).toEqual({ email: "asha@example.com", password: "a long password" });
  expect(sent.find(({ call }) => call === "POST /auth/otp/verify")?.body).toEqual({ code: "123456" });
});

it("shows a wrong password and empties the field", async () => {
  backend["POST /auth/login"] = error(401, "wrong_login", "Email or password is wrong.");
  const { user } = open("/login");
  await logIn(user);
  expect((await screen.findByRole("alert")).textContent).toBe("Email or password is wrong.");
  expect(screen.getByLabelText<HTMLInputElement>("Password").value).toBe("");
  expect(count("POST /auth/refresh")).toBe(1); // only from opening the page
});

it("does not send an empty form", async () => {
  const { user } = open("/login");
  await user.click(await screen.findByRole("button", { name: "Continue" }));
  await screen.findByText("Enter your email.");
  await screen.findByText("Enter your password.");
  expect(count("POST /auth/login")).toBe(0);
});

it("shows the password only when asked", async () => {
  const { user } = open("/login");
  const field = await screen.findByLabelText<HTMLInputElement>("Password");
  expect(field.type).toBe("password");
  await user.click(screen.getByRole("button", { name: "Show: Password" }));
  expect(field.type).toBe("text");
});

it("sets up the code once, and logs in only after the recovery codes are saved", async () => {
  backend["POST /auth/login"] = { body: { next: "set_up_otp", session: null } };
  backend["POST /auth/otp/setup"] = { body: { secret: "ABCDEFGHIJ", uri: "otpauth://totp/x?secret=ABCDEFGHIJ" } };
  backend["POST /auth/otp/confirm"] = { body: { session, recovery_codes: ["AAAA-BBBB", "CCCC-DDDD"] } };
  const { user, at } = open("/login");
  await logIn(user);
  await screen.findByText("ABCD EFGH IJ");
  screen.getByTitle("QR code for the authenticator app");
  await user.type(screen.getByLabelText("Enter the 6-digit code from the app"), "123 456");
  await user.click(screen.getByRole("button", { name: "Confirm the code" }));
  await heading("Save your recovery codes");
  screen.getByText("AAAA-BBBB");
  const go = screen.getByRole<HTMLButtonElement>("button", { name: "Open the Admin portal" });
  expect(go.disabled).toBe(true);
  await user.click(screen.getByRole("checkbox"));
  await user.click(go);
  await heading("Dashboard");
  expect(at()).toBe("/");
  expect(count("POST /auth/otp/setup")).toBe(1);
});

it("accepts a recovery code when the phone is lost", async () => {
  backend["POST /auth/otp/verify"] = error(401, "wrong_code", "The code is wrong.");
  const { user } = open("/login/code");
  await user.click(await screen.findByRole("button", { name: "I do not have my phone" }));
  await user.type(screen.getByLabelText("Recovery code"), "ABCD-EFGH-IJKL-MNOP");
  await user.click(screen.getByRole("button", { name: "Log in" }));
  expect((await screen.findByRole("alert")).textContent).toBe("The code is wrong.");
  expect(sent.at(-1)?.body).toEqual({ code: "ABCD-EFGH-IJKL-MNOP" });
});

it("lets nobody pass with a temporary password", async () => {
  backend["GET /auth/me"] = { body: { ...session, must_change_password: true } };
  backend["POST /auth/change-password"] = { status: 204 };
  const { user, at } = open("/customers");
  await heading("Set a new password");
  expect(count("GET /dashboard?days=30")).toBe(0);
  await user.type(screen.getByLabelText("Temporary password"), "temporary");
  await user.type(screen.getByLabelText("New password"), "too short");
  await user.type(screen.getByLabelText("New password again"), "something else");
  await user.click(screen.getByRole("button", { name: "Save password" }));
  await screen.findByText("Use at least 12 characters.");
  await user.type(screen.getByLabelText("New password"), " but now long");
  await user.click(screen.getByRole("button", { name: "Save password" }));
  await screen.findByText("This is not the same password.");
  await user.clear(screen.getByLabelText("New password again"));
  await user.type(screen.getByLabelText("New password again"), "too short but now long");
  await user.click(screen.getByRole("button", { name: "Save password" }));
  await heading("Dashboard");
  expect(at()).toBe("/");
  expect(sent.find(({ call }) => call === "POST /auth/change-password")?.body).toEqual({
    current_password: "temporary",
    new_password: "too short but now long",
  });
});

it("shows the numbers of the dashboard, and what waits in the menu", async () => {
  backend["GET /auth/me"] = { body: session };
  open();
  await screen.findByText("1,200");
  screen.getByText("75%"); // delivered of sent
  screen.getByText("25%");
  screen.getByText("188"); // not asked yet
  const row = screen.getByRole("row", { name: /New year offer/ });
  within(row).getByText("Sending");
  within(row).getByText("420");
  const menu = within(screen.getByRole("navigation"));
  menu.getByRole("link", { name: "Follow-ups 3 waiting" });
  menu.getByRole("link", { name: "Approvals 1 waiting" });
  menu.getByRole("link", { name: "Alerts" });
  screen.getByText("Campaign to approve");
  screen.getByText("Open follow-ups");
  expect(screen.queryByText("Open alerts")).toBeNull();
  expect(screen.queryByText("All sending is stopped.")).toBeNull();
});

it("changes the period and warns about an emergency stop", async () => {
  backend["GET /auth/me"] = { body: session };
  backend["GET /dashboard?days=7"] = { body: { ...dashboard, sending_paused: true, messages: { ...none }, recent_campaigns: [] } };
  const { user } = open();
  await user.selectOptions(await screen.findByLabelText("Period"), "Last 7 days");
  await screen.findByText("All sending is stopped.");
  expect(screen.getAllByText("0%")).toHaveLength(3); // and not NaN
  screen.getByText("There is no campaign yet.");
});

it("logs out, and forgets the data of this user", async () => {
  backend["GET /auth/me"] = { body: session };
  backend["POST /auth/logout"] = { status: 204 };
  const { user, at } = open();
  await user.click(await screen.findByRole("button", { name: "Log out" }));
  await heading("Admin login");
  expect(at()).toBe("/login");
  expect(screen.queryByText("1,200")).toBeNull();
});

it("goes to the login when the session ended meanwhile", async () => {
  backend["GET /auth/me"] = { body: session };
  backend["GET /dashboard?days=30"] = NOT_LOGGED_IN;
  const { at } = open();
  await heading("Admin login");
  expect(at()).toBe("/login");
});

it("offers another try when the server is away", async () => {
  let isAway = true;
  backend["GET /auth/me"] = () => (isAway ? error(503, "not_available", "This does not work right now.") : { body: session });
  const { user } = open();
  await waitFor(() => screen.getByRole("alert"), { timeout: 8000 });
  isAway = false;
  await user.click(screen.getByRole("button", { name: "Try again" }));
  await heading("Dashboard");
}, 12_000);

it("explains a wrong address", async () => {
  backend["GET /auth/me"] = { body: session };
  open("/nothing-here");
  await screen.findByText("This page does not exist.");
});
