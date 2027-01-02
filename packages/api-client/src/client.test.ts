import { beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError, api, errorText, keepSession, query, setUpApi, type Session } from "./client";

const session = (csrf: string) => ({ csrf_token: csrf }) as Session;
const answer = (status: number, body?: unknown) =>
  new Response(body === undefined ? null : JSON.stringify(body), { status });
const refused = (code = "not_logged_in") => answer(401, { error: { code, message: "Please log in." } });

const onLoggedOut = vi.fn();
const server = vi.fn<(path: string, options: RequestInit) => Promise<Response>>();
const calls = () => server.mock.calls.map(([path, options]) => `${options.method} ${path.replace("/api/v1", "")}`);
const headers = (call: number) => server.mock.calls[call]![1].headers as Record<string, string>;

beforeEach(() => {
  server.mockReset();
  onLoggedOut.mockReset();
  vi.stubGlobal("fetch", server);
  setUpApi({ portal: "admin", onLoggedOut });
});

describe("requests", () => {
  it("names the portal, and sends the CSRF token only with changes", async () => {
    keepSession(session("token-1"));
    server.mockImplementation(async () => answer(200, { ok: true }));
    await api.get("/tags");
    await api.post("/tags", { name: "VIP" });
    expect(headers(0)).toEqual({ "X-Portal": "admin" });
    expect(headers(1)).toMatchObject({ "X-CSRF-Token": "token-1", "Content-Type": "application/json" });
    expect(server.mock.calls[1]![1]).toMatchObject({ body: '{"name":"VIP"}', credentials: "same-origin" });
  });

  it("lets the browser describe a file", async () => {
    server.mockResolvedValue(answer(200, {}));
    await api.post("/contacts/import", new FormData());
    expect(headers(0)).not.toHaveProperty("Content-Type");
    expect(server.mock.calls[0]![1].body).toBeInstanceOf(FormData);
  });

  it("loads every page of a list", async () => {
    server.mockImplementation(async (path) => answer(200, path.endsWith("page=1") ? { items: [1, 2], total: 3 } : { items: [3], total: 3 }));
    expect(await api.all("/users")).toEqual([1, 2, 3]);
    expect(server).toHaveBeenCalledTimes(2);
  });

  it("leaves out filters that are not set", () => {
    expect(query({ search: "a & b", tag: "", page: 2, more: undefined })).toBe("?search=a+%26+b&page=2");
    expect(query({ tag: "" })).toBe("");
  });

  it("returns nothing for an answer without a body", async () => {
    server.mockResolvedValue(answer(204));
    expect(await api.delete("/contacts/1")).toBeUndefined();
  });
});

describe("errors", () => {
  it("keeps the code, text and fields of the backend", async () => {
    server.mockResolvedValue(answer(422, { error: { code: "wrong_input", message: "Wrong.", fields: { name: "Too long" } } }));
    const error = await api.post("/tags").catch((e: unknown) => e);
    expect(error).toMatchObject({ status: 422, code: "wrong_input", message: "Wrong.", fields: { name: "Too long" } });
  });

  it("explains a missing connection and an answer that is not ours", async () => {
    server.mockRejectedValueOnce(new TypeError("Failed to fetch"));
    expect(await api.get("/tags").catch(errorText)).toContain("cannot be reached");
    server.mockResolvedValueOnce(new Response("<html>Bad gateway</html>", { status: 502 }));
    expect(await api.get("/tags").catch((e: ApiError) => [e.status, e.message])).toEqual([502, "Something went wrong. Please try again."]);
    expect(errorText(new Error("secret detail"))).toBe("Something went wrong. Please try again.");
  });
});

describe("when the access token ends", () => {
  it("refreshes once for all requests, and repeats them with the new CSRF token", async () => {
    keepSession(session("old"));
    let isFresh = false;
    server.mockImplementation(async (path) => {
      if (path.endsWith("/auth/refresh")) {
        isFresh = true;
        return answer(200, session("new"));
      }
      return isFresh ? answer(200, path) : refused();
    });
    await Promise.all([api.get("/tags"), api.post("/tags", {}), api.get("/users")]);
    expect(calls().filter((call) => call === "POST /auth/refresh")).toHaveLength(1);
    const again = server.mock.calls.findLast(([path, options]) => path.endsWith("/tags") && options.method === "POST");
    expect((again![1].headers as Record<string, string>)["X-CSRF-Token"]).toBe("new");
    expect(onLoggedOut).not.toHaveBeenCalled();
  });

  it("logs out when the refresh is refused", async () => {
    server.mockImplementation(async () => refused());
    await expect(api.get("/tags")).rejects.toMatchObject({ status: 401 });
    expect(calls()).toEqual(["GET /tags", "POST /auth/refresh"]);
    expect(onLoggedOut).toHaveBeenCalledOnce();
  });

  it("does not log out because of a fault", async () => {
    server.mockImplementation(async (path) => (path.endsWith("/refresh") ? answer(503) : refused()));
    await expect(api.get("/tags")).rejects.toMatchObject({ status: 503 });
    expect(onLoggedOut).not.toHaveBeenCalled();
  });

  it("never refreshes for a wrong password or code", async () => {
    server.mockImplementation(async () => refused("wrong_login"));
    for (const path of ["/auth/login", "/auth/otp/verify", "/auth/logout"])
      await expect(api.post(path, {})).rejects.toMatchObject({ code: "wrong_login" });
    expect(server).toHaveBeenCalledTimes(3);
    expect(onLoggedOut).not.toHaveBeenCalled();
  });
});
