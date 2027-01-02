// The pages behind the login, used like a person with a pretend backend.
import type { Schemas } from "@whatsapp/api-client";
import { useFilters } from "@whatsapp/features";
import { act, renderHook, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { backend, count, error, heading, none, open, page, sent, session, testPortal } from "@whatsapp/features/testing";
import { routes } from "./app/router";

testPortal("admin", routes);

const TIME = "2027-01-01T04:30:00Z"; // 10:00 in India
const body = (call: string) => sent.findLast((one) => one.call === call)?.body;
const dialog = async () => within(await screen.findByRole("dialog"));

beforeEach(() => {
  backend["GET /auth/me"] = { body: session };
  backend["GET /tags"] = { body: [{ id: "t1", name: "VIP", contact_count: 1, created_at: TIME }, { id: "t2", name: "Pune", contact_count: 1, created_at: TIME }] };
  backend["GET /users?page_size=100&page=1"] = page(
    { ...session.user, is_active: true, locked_until: null, last_login_at: TIME },
    { id: "2", name: "Ravi", email: "ravi@example.com", role: "staff", is_active: true, locked_until: null, last_login_at: null },
  );
});

describe("customers", () => {
  const contact: Schemas["ContactDetailsDto"] = {
    id: "c1", name: "Asha Patil", phone: "919876543210", consent_status: "none", consented_at: null, opted_out_at: null,
    last_interested_at: null, created_at: TIME, tags: [{ id: "t1", name: "VIP" }], consent_history: [],
  };

  it("keeps both filters when they change quickly, and goes back to the first page", async () => {
    backend["GET /contacts?search=old&page=2"] = page(contact);
    backend["GET /contacts?page=1"] = page(contact);
    backend["GET /contacts?consent_status=granted&page=1"] = page();
    const { user, at } = open("/customers?search=old&page=2");
    await screen.findByText("91 98765 43210");
    await user.clear(screen.getByLabelText("Search"));
    await user.click(screen.getByRole("button", { name: "Search" }));
    await user.selectOptions(screen.getByLabelText("Offers"), "Agreed");
    await screen.findByText("No customer fits. Try another search.");
    expect(at()).toBe("/customers?consent_status=granted");
  });

  it("adds a customer, and explains a wrong number next to the field", async () => {
    backend["GET /contacts?page=1"] = page();
    backend["GET /contacts/c1"] = { body: contact };
    backend["POST /contacts"] = { status: 422, body: { error: { code: "wrong_input", message: "Wrong.", fields: { phone: "Value error, no" } } } };
    const { user, at } = open("/customers");
    await user.click(await screen.findByRole("button", { name: "Add customer" }));
    const form = await dialog();
    await user.type(form.getByLabelText("Phone"), "123");
    await user.click(await form.findByRole("checkbox", { name: "VIP" }));
    await user.click(form.getByRole("button", { name: "Add customer" }));
    await form.findByText("Enter an Indian mobile number with 10 digits.");
    backend["POST /contacts"] = { body: contact };
    await user.click(form.getByRole("button", { name: "Add customer" }));
    await heading("Asha Patil");
    expect(at()).toBe("/customers/c1");
    expect(body("POST /contacts")).toEqual({ phone: "123", name: null, tag_ids: ["t1"] });
  });

  it("saves consent with this very second, or with the Indian time that was typed", async () => {
    backend["GET /contacts/c1"] = { body: contact };
    backend["POST /contacts/c1/consent"] = { body: {} };
    const { user } = open("/customers/c1");
    for (const [time, expected] of [[null, null], ["2026-12-01T10:30", "2026-12-01T10:30:00+05:30"]] as const) {
      await user.click(await screen.findByRole("button", { name: "Save consent" }));
      const form = await dialog();
      await user.selectOptions(form.getByLabelText("How did the customer agree?"), "Billing form");
      if (time) {
        await user.clear(form.getByLabelText("When?"));
        await user.type(form.getByLabelText("When?"), time);
      }
      await user.click(form.getByRole("button", { name: "Save consent" }));
      await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
      expect(body("POST /contacts/c1/consent")).toEqual({ source: "billing_form", occurred_at: expected, proof_note: null });
    }
  });

  it("asks before it erases, and needs a reason to undo a STOP", async () => {
    backend["GET /contacts/c1"] = { body: { ...contact, consent_status: "opted_out" } };
    backend["GET /contacts?page=1"] = page();
    backend["DELETE /contacts/c1"] = { status: 204 };
    const { user, at } = open("/customers/c1");
    await user.click(await screen.findByRole("button", { name: "Undo the STOP" }));
    expect((await dialog()).getByLabelText<HTMLTextAreaElement>("Why do you undo the STOP?").required).toBe(true);
    expect(screen.queryByRole("button", { name: "Save a STOP" })).toBeNull();
    await user.click((await dialog()).getByRole("button", { name: "Cancel" }));
    await user.click(screen.getByRole("button", { name: "Erase this customer" }));
    expect(count("DELETE /contacts/c1")).toBe(0);
    await user.click((await dialog()).getByRole("button", { name: "Erase for good" }));
    await heading("Customers");
    expect(at()).toBe("/customers");
  });

  it("uploads a file and waits for the result", async () => {
    const upload = { id: "i1", file_name: "new.csv", status: "processing", total_rows: 0, added_rows: 0, merged_rows: 0, rejected_rows: 0, error: null, created_at: TIME };
    backend["POST /contacts/import"] = { body: upload };
    let asked = 0;
    backend["GET /imports/i1"] = () => ({ body: asked++ ? { ...upload, status: "completed", total_rows: 12, added_rows: 9, rejected_rows: 3 } : upload });
    const { user } = open("/customers/upload");
    const field = await screen.findByLabelText<HTMLInputElement>(/Choose a file/);
    await user.upload(field, new File(["x"], "new.csv"));
    await screen.findByText("Reading the rows…");
    await screen.findByText("Finished", {}, { timeout: 3000 });
    screen.getByRole("button", { name: "Download the rejected rows" });
    expect((body("POST /contacts/import") as FormData).get("file")).toMatchObject({ name: "new.csv" });
  });
});

it("keeps two changes of the filters in the same moment", () => {
  const { result } = renderHook(() => useFilters("a", "b"), { wrapper: MemoryRouter });
  act(() => {
    result.current.change({ a: "1" });
    result.current.change({ b: "2" });
  });
  expect(result.current.filters).toEqual({ a: "1", b: "2" });
});

describe("campaigns", () => {
  const template = { id: "m1", name: "offer", language: "en", body: "Hi {{1}}, get {{2}} off.", header: "", footer: "", buttons: [], variables: ["1", "2"], can_use: true, problem: null };
  const campaign: Schemas["CampaignDetailsDto"] = {
    id: "k1", name: "Diwali", status: "draft", template_id: "m1", variables: {}, audience: { all_customers: true, tag_ids: [], match: "any" },
    requires_approval: false, scheduled_at: null, estimated_cost: null, pause_reason: null, created_by: "1", created_at: TIME, confirmed_at: null,
    approved_at: null, started_at: null, completed_at: null, template_name: "offer", body: template.body, messages: {},
  };
  const preview = {
    can_confirm: true, problems: [], missing_variables: [], customers: 340, eligible: 312, blocked: { no_consent: 19, opted_out: 6, weekly_limit: 3 },
    sample: { header: "", body: "", footer: "", buttons: [] }, estimated_cost: "317.76", days_needed: 1,
  };
  const report = { campaign_id: "k1", name: "Diwali", status: "sending", created_by_name: "Ravi", started_at: TIME, completed_at: null, totals: { ...none, customers: 10, waiting: 4, sent: 5, skipped: 1 }, skipped_because: { opted_out: 1 }, failures: [], replied: 2, opted_out: 1, estimated_cost: "10.18", cost_of_delivered: "5.09" };

  beforeEach(() => {
    backend["GET /templates?page_size=100&page=1"] = page(template, { ...template, id: "m2", name: "photo", can_use: false });
    backend["GET /campaigns/k1"] = { body: campaign };
    backend["GET /campaigns/k1/preview"] = { body: preview };
    backend["GET /campaigns/k1/report"] = { body: report };
  });

  it("writes a draft and leaves out empty gaps", async () => {
    backend["POST /campaigns"] = { body: campaign };
    const { user, at } = open("/campaigns/new");
    await user.type(await screen.findByLabelText("Name of the campaign"), "Diwali");
    expect(screen.queryByRole("option", { name: /photo/ })).toBeNull();
    await user.selectOptions(screen.getByLabelText("Template"), "offer (English)");
    await user.selectOptions(screen.getByLabelText("Gap {{1}}"), "Name of the customer");
    await user.type(screen.getByLabelText("If there is no name, for {{1}}"), "friend");
    await user.type(screen.getByLabelText("Text for {{2}}"), " ");
    screen.getByText(/^Hi Asha, get/);
    await user.click(await screen.findByRole("checkbox", { name: "VIP" }));
    expect(screen.queryByRole("button", { name: "Confirm and send" })).toBeNull();
    await user.click(screen.getByRole("button", { name: "Save and check" }));
    await waitFor(() => expect(at()).toBe("/campaigns/k1"));
    expect(body("POST /campaigns")).toEqual({
      name: "Diwali", template_id: "m1", variables: { "1": { use: "customer_name", text: "friend" } },
      audience: { all_customers: false, tag_ids: ["t1"], match: "any" },
    });
  });

  it("confirms only what is saved, and only after a question", async () => {
    backend["POST /campaigns/k1/confirm"] = () => {
      backend["GET /campaigns/k1"] = { body: { ...campaign, status: "sending" } };
      return { body: campaign };
    };
    backend["PATCH /campaigns/k1"] = { body: campaign };
    const { user } = open("/campaigns/k1");
    await screen.findByText("312");
    await user.type(screen.getByLabelText("Name of the campaign"), " 2");
    expect(screen.queryByRole("button", { name: "Confirm and send" })).toBeNull();
    await user.click(screen.getByRole("button", { name: "Save and check" }));
    const confirm = await screen.findByRole("button", { name: "Confirm and send" });
    await waitFor(() => expect(confirm).toHaveProperty("disabled", false));
    await user.click(confirm);
    expect(count("POST /campaigns/k1/confirm")).toBe(0);
    const form = await dialog();
    form.getByText("₹317.76");
    await user.click(form.getByRole("button", { name: "Send now" }));
    await screen.findByText("6 of 10 messages are done");
    expect(body("POST /campaigns/k1/confirm")).toEqual({ scheduled_at: null });
    expect(count("POST /campaigns/k1/confirm")).toBe(1);
  });

  it("waits for the new numbers after a change", async () => {
    backend["PATCH /campaigns/k1"] = () => {
      backend["GET /campaigns/k1/preview"] = () => new Promise(() => {}); // takes very long
      return { body: campaign };
    };
    const { user } = open("/campaigns/k1");
    await screen.findByText("312");
    await user.type(screen.getByLabelText("Name of the campaign"), "x");
    await user.click(screen.getByRole("button", { name: "Save and check" }));
    await screen.findByText("Draft saved");
    expect(screen.queryByRole("button", { name: "Confirm and send" })).toHaveProperty("disabled", true);
  });

  it("plans a campaign in Indian time", async () => {
    backend["POST /campaigns/k1/confirm"] = error(422, "no_customers", "No customer can get this message now.");
    const { user } = open("/campaigns/k1");
    const confirm = await screen.findByRole("button", { name: "Confirm and send" });
    await waitFor(() => expect(confirm).toHaveProperty("disabled", false));
    await user.click(confirm);
    const form = await dialog();
    await user.click(form.getByRole("radio", { name: /Send later/ }));
    const field = form.getByLabelText<HTMLInputElement>("Day and time");
    await user.type(field, field.max);
    await user.click(form.getByRole("button", { name: "Plan it" }));
    await form.findByText("No customer can get this message now.");
    expect(body("POST /campaigns/k1/confirm")).toEqual({ scheduled_at: `${field.max}:00+05:30` });
  });

  it("does not allow sending while something is missing", async () => {
    backend["GET /campaigns/k1/preview"] = { body: { ...preview, can_confirm: false, problems: ["missing_variables"] } };
    open("/campaigns/k1");
    await screen.findByText("Fill every gap in the message.");
    for (const name of ["Confirm and send", "Send a test message"]) expect(screen.getByRole("button", { name })).toHaveProperty("disabled", true);
  });

  it("warns before unsaved changes are lost", async () => {
    const ask = vi.spyOn(window, "confirm").mockReturnValue(false);
    const { user, at } = open("/campaigns/k1");
    await user.type(await screen.findByLabelText("Name of the campaign"), "x");
    await user.click(screen.getByRole("link", { name: "Dashboard" }));
    expect(ask).toHaveBeenCalledOnce();
    expect(at()).toBe("/campaigns/k1");
  });

  it("offers only the buttons that fit the status", async () => {
    backend["GET /campaigns/k1"] = { body: { ...campaign, status: "paused", pause_reason: "template_changed" } };
    open("/campaigns/k1");
    await screen.findByText(/The template was changed at Meta/);
    screen.getByRole("button", { name: "Go on" });
    for (const name of ["Pause", "Approve"]) expect(screen.queryByRole("button", { name })).toBeNull();
  });

  it("explains the report", async () => {
    open("/campaigns/k1/report");
    await screen.findByText("Skipped: the customer said STOP");
    screen.getByText("₹5.09");
    screen.getByText("50%"); // 5 of 10 sent
  });

  it("approves a campaign after a question", async () => {
    backend["GET /campaigns?status=pending_approval&page=1"] = page({ ...campaign, status: "pending_approval", estimated_cost: "87.59", created_by_name: "Ravi" });
    backend["GET /campaigns/k1"] = { body: { ...campaign, status: "pending_approval", messages: { queued: 86 } } };
    backend["POST /campaigns/k1/approve"] = { body: campaign };
    const { user } = open("/approvals");
    await screen.findByText("86");
    await user.click(screen.getByRole("button", { name: "Approve" }));
    expect(count("POST /campaigns/k1/approve")).toBe(0);
    await user.click((await dialog()).getByRole("button", { name: "Approve" }));
    await waitFor(() => expect(count("POST /campaigns/k1/approve")).toBe(1));
  });
});

it("closes a follow-up with a note, and shows the chat from old to new", async () => {
  const message = (text: string, hour: number) => ({ type: "text", text, received_at: `2027-01-01T0${hour}:00:00Z`, our_reply: null });
  const item = { id: "f1", reason: "may_be_stop", status: "open", created_at: TIME, contact_id: "c1", customer_name: "Asha", customer_phone: "919876543210", consent_status: "granted", assigned_to: null, assigned_to_name: null, note: null, closed_at: null, messages: [message("second", 2), message("first", 1)] };
  backend["GET /follow-ups?page=1"] = page(item, { ...item, id: "f2", customer_name: "Bala", reason: "no_match" });
  backend["POST /follow-ups/f2/close"] = { status: 204 };
  const { user } = open("/follow-ups");
  await screen.findByText(/Closing this does not do it/);
  const chat = screen.getByRole("region", { name: "Messages" }).textContent!;
  expect(chat.indexOf("first")).toBeLessThan(chat.indexOf("second"));
  await user.type(screen.getByLabelText("What did you agree with the customer?"), "for Asha");
  await user.click(screen.getByRole("button", { name: /Bala/ }));
  await screen.findByLabelText<HTMLTextAreaElement>("What did you agree with the customer?");
  await waitFor(() => expect(screen.getByLabelText<HTMLTextAreaElement>("What did you agree with the customer?").value).toBe("")); // never the note of another customer
  await user.click(screen.getByRole("button", { name: "Close follow-up" }));
  expect(count("POST /follow-ups/f2/close")).toBe(0); // the note is needed
  await user.type(screen.getByLabelText("What did you agree with the customer?"), "Comes on Sunday");
  await user.click(screen.getByRole("button", { name: "Close follow-up" }));
  await waitFor(() => expect(body("POST /follow-ups/f2/close")).toEqual({ note: "Comes on Sunday" }));
});

it("changes and switches off an automatic reply, but never the one for STOP", async () => {
  const rule = { id: "r1", name: "Price", language: "en", action: "reply", keywords: ["price"], reply_text: "List", is_active: true, created_at: TIME, updated_at: TIME };
  backend["GET /auto-replies"] = { body: [rule, { ...rule, id: "r2", name: "Stop", action: "opt_out", keywords: ["stop"] }] };
  backend["PATCH /auto-replies/r1"] = { body: rule };
  const { user } = open("/auto-replies");
  await user.click(await screen.findByRole("button", { name: "Price" }));
  await user.type(screen.getByLabelText("Words"), ", rate ,, cost");
  await user.click(screen.getByRole("button", { name: "Save" }));
  await screen.findByText("Saved.");
  expect(body("PATCH /auto-replies/r1")).toEqual({ name: "Price", language: "en", reply_text: "List", keywords: ["price", "rate", "cost"] });
  await user.click(screen.getByRole("button", { name: "Switch off" }));
  await waitFor(() => expect(body("PATCH /auto-replies/r1")).toEqual({ is_active: false }));
  await user.click(screen.getByRole("button", { name: "Stop" }));
  await screen.findByRole("heading", { name: "Change “Stop”" });
  expect(screen.queryByRole("button", { name: "Switch off" })).toBeNull();
});

it("creates a staff account and shows the password once", async () => {
  backend["POST /users"] = { body: { user: { name: "Sunil" }, temporary_password: "abcd-efgh" } };
  const { user } = open("/staff");
  const own = within(await screen.findByRole("row", { name: /Asha Admin/ }));
  own.getByText("This is you");
  expect(own.queryByRole("button")).toBeNull();
  within(screen.getByRole("row", { name: /Ravi/ })).getByText("New, not logged in yet");
  await user.click(screen.getByRole("button", { name: "Create account" }));
  const form = await dialog();
  await user.type(form.getByLabelText("Name"), "Sunil");
  await user.type(form.getByLabelText("Email"), "sunil@example.com");
  await user.click(form.getByRole("button", { name: "Create account" }));
  await screen.findByText("abcd-efgh");
  expect(body("POST /users")).toEqual({ name: "Sunil", email: "sunil@example.com" });
  await user.click((await dialog()).getByRole("button", { name: "Done" }));
  expect(screen.queryByText("abcd-efgh")).toBeNull();
});

it("shows older activity when asked", async () => {
  const row = { id: 9, action: "campaign.confirmed", record_type: "campaign", record_id: "k1", details: {}, ip_address: "203.0.113.1", created_at: TIME };
  backend["GET /users/2/activity"] = { body: { items: [row], next_before: 9 } };
  backend["GET /users/2/activity?before=9"] = { body: { items: [{ ...row, id: 8, action: "auth.login", record_type: "session" }], next_before: null } };
  const { user } = open("/staff/2");
  await heading("Activity of Ravi");
  await user.click(await screen.findByRole("button", { name: "Show older" }));
  await screen.findByText("Logged in");
  screen.getByText("Confirmed a campaign");
  expect(screen.queryByRole("button", { name: "Show older" })).toBeNull();
});

it("leads from an alert to the place where it is solved", async () => {
  backend["GET /alerts?resolved=false&page=1"] = page({ id: "a1", key: "token_expired", message: "All sending stopped.", details: {}, created_at: TIME, resolved_at: null, resolved_by_name: null });
  backend["GET /alerts?resolved=true&page=1"] = page();
  backend["POST /alerts/a1/resolve"] = error(422, "sending_still_paused", "Sending is still paused. Start it again first.");
  backend["GET /settings/whatsapp"] = { body: { connection: "working", sending_paused: true, pause_reason: "token_expired", paused_at: TIME, daily_limit: 250 } };
  backend["POST /settings/whatsapp/resume"] = () => {
    backend["GET /settings/whatsapp"] = { body: { connection: "working", sending_paused: false } };
    return { body: {} };
  };
  const { user } = open("/alerts");
  await user.click(await screen.findByRole("button", { name: "Mark as solved" }));
  await screen.findByText("Sending is still paused. Start it again first.");
  await user.click(screen.getByRole("link", { name: "Open WhatsApp settings" }));
  await screen.findByText("250 customers in 24 hours");
  await user.click(screen.getByRole("button", { name: "Start sending again" }));
  await screen.findByText("Sending is on");
});

it("copies the templates from Meta", async () => {
  backend["GET /templates?page=1"] = page();
  backend["POST /templates/sync"] = { body: { total: 5, approved: 4, added: 1, changed: 0, removed: 0 } };
  const { user } = open("/templates");
  await user.click(await screen.findByRole("button", { name: "Copy from Meta now" }));
  await screen.findByText(/Meta has 5 templates, 4 of them approved/);
});
