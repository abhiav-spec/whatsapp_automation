// What is different for staff. The shared pages are tested with the Admin portal.
import { screen, waitFor, within } from "@testing-library/react";
import { beforeEach, expect, it } from "vitest";
import { NOT_LOGGED_IN, backend, count, dashboard, heading, none, open, page, sent, session as admin, testPortal } from "@whatsapp/features/testing";
import { routes } from "./app/router";

testPortal("staff", routes);

const TIME = "2027-01-01T04:30:00Z";
const session = { ...admin, user: { id: "2", name: "Ravi", email: "ravi@example.com", role: "staff" as const } };
const campaign = {
  id: "k1", name: "Diwali", status: "pending_approval", template_id: "m1", variables: {}, audience: { all_customers: true, tag_ids: [], match: "any" },
  requires_approval: true, scheduled_at: null, estimated_cost: "10.18", pause_reason: null, created_by: "2", created_at: TIME, confirmed_at: TIME,
  approved_at: null, started_at: null, completed_at: null, template_name: "offer", body: "Hi", messages: { queued: 10 }, created_by_name: "Ravi",
};

beforeEach(() => {
  backend["GET /auth/me"] = { body: session };
  backend["GET /dashboard?days=30"] = { body: { ...dashboard, open_alerts: null } };
  backend["GET /tags"] = { body: [] };
});

it("logs in without a code, and opens the page that was wanted", async () => {
  backend["GET /auth/me"] = NOT_LOGGED_IN;
  backend["POST /auth/login"] = { body: { next: "logged_in", session } };
  backend["GET /follow-ups?page=1"] = page();
  const { user, at } = open("/follow-ups");
  await heading("Staff login");
  await user.type(screen.getByLabelText("Email"), "ravi@example.com");
  await user.type(screen.getByLabelText("Password"), "a long password");
  await user.click(screen.getByRole("button", { name: "Log in" }));
  await heading("Follow-ups");
  expect(at()).toBe("/follow-ups");
  expect(screen.queryByLabelText("For")).toBeNull();
});

it("asks for a new password after the first login", async () => {
  backend["GET /auth/me"] = { body: { ...session, must_change_password: true } };
  open("/");
  await heading("Set a new password");
});

it("has a menu with five pages, and none for admins", async () => {
  open();
  const menu = within(await screen.findByRole("navigation", { name: "Main menu" }));
  await menu.findByRole("link", { name: "Follow-ups 3 waiting" });
  expect(menu.getAllByRole("link").map((link) => link.getAttribute("href"))).toEqual(["/", "/customers", "/campaigns", "/templates", "/follow-ups"]);
});

it.each(["/approvals", "/auto-replies", "/staff", "/staff/1", "/alerts", "/settings"])("does not know the admin page %s", async (path) => {
  open(path);
  await screen.findByText("This page does not exist.");
});

it("shows only the own work on the dashboard", async () => {
  backend["GET /dashboard?days=30"] = { body: { ...dashboard, open_alerts: null, sending_paused: true } };
  open();
  await screen.findByText(/An admin must start it again/);
  expect(screen.getByRole("link", { name: /Campaign waits/ }).getAttribute("href")).toBe("/campaigns?status=pending_approval");
  expect(screen.queryByRole("link", { name: "alerts" })).toBeNull();
  expect(screen.queryByRole("columnheader", { name: "Created by" })).toBeNull();
});

it("never asks the backend for something that only admins may see", async () => {
  backend["GET /contacts?page=1"] = page({ id: "c1", name: "Asha", phone: "919876543210", consent_status: "granted", last_interested_at: null, created_at: TIME, tags: [] });
  backend["GET /campaigns?page=1"] = page(campaign);
  backend["GET /templates?page=1"] = page();
  const { user } = open("/customers");
  await screen.findByText("91 98765 43210");
  expect(screen.queryByRole("button", { name: "Download CSV" })).toBeNull();
  await user.click(screen.getByRole("link", { name: "Campaigns" }));
  await screen.findByRole("link", { name: "Diwali" });
  expect(screen.queryByLabelText("Created by")).toBeNull();
  await user.click(screen.getByRole("link", { name: "Templates" }));
  await screen.findByText(/Ask an admin to copy them from Meta/);
  expect(screen.queryByRole("button", { name: "Copy from Meta now" })).toBeNull();
  expect(sent.filter(({ call }) => /\/(users|alerts|settings|auto-replies)/.test(call))).toEqual([]);
});

it("cannot erase a customer or undo a STOP, but can save one", async () => {
  const contact = { id: "c1", name: "Asha", phone: "919876543210", consent_status: "opted_out", last_interested_at: null, created_at: TIME, tags: [], consent_history: [] };
  backend["GET /contacts/c1"] = { body: contact };
  const { unmount } = open("/customers/c1");
  await screen.findByText(/ask an admin to undo the STOP/);
  for (const name of ["Undo the STOP", "Erase this customer", "Save consent"]) expect(screen.queryByRole("button", { name })).toBeNull();
  unmount();
  backend["GET /contacts/c1"] = { body: { ...contact, consent_status: "granted" } };
  open("/customers/c1");
  await screen.findByRole("button", { name: "Save a STOP" });
});

it("waits for an admin to approve, and can still cancel", async () => {
  backend["GET /campaigns/k1"] = { body: campaign };
  backend["GET /campaigns/k1/report"] = { body: { totals: { ...none, customers: 10, waiting: 10 }, status: "pending_approval", created_by_name: "Ravi" } };
  backend["POST /campaigns/k1/cancel"] = { body: campaign };
  const { user } = open("/campaigns/k1");
  await screen.findByText(/until an admin approves/);
  expect(screen.queryByRole("button", { name: "Approve" })).toBeNull();
  await user.click(screen.getByRole("button", { name: "Cancel campaign" }));
  await user.click(screen.getByRole("button", { name: "Cancel for good" }));
  await waitFor(() => expect(count("POST /campaigns/k1/cancel")).toBe(1));
});
