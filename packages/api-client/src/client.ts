// Calls the backend: cookies, CSRF token, errors, and a new access token when the old one ends.
import type { components } from "./generated/schema";

export type Schemas = components["schemas"];
export type Session = Schemas["SessionDto"];
export type Portal = "admin" | "staff";

type ErrorBody = { code: string; message: string; fields?: Record<string, string> };
/** One page of a list. */
export type Page<T> = { items: T[]; total: number; page: number; page_size: number };
type Method = "GET" | "POST" | "PATCH" | "DELETE";

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
    readonly fields: Record<string, string> = {},
  ) {
    super(message);
  }
}

const ADDRESS = "/api/v1"; // the same address as the page, so the cookies stay private
const OFFLINE = "The server cannot be reached. Check your internet and try again.";
const BROKEN = "Something went wrong. Please try again.";

let portal: Portal = "staff";
let csrfToken = ""; // only in memory, never in browser storage
let refreshing: Promise<boolean> | null = null;
let onLoggedOut = () => {};

export function setUpApi(options: { portal: Portal; onLoggedOut: () => void }): void {
  ({ portal, onLoggedOut } = options);
  csrfToken = "";
  refreshing = null;
}

/** Call this with every session that the backend sends. */
export function keepSession(session: Session): Session {
  csrfToken = session.csrf_token;
  return session;
}

async function send(method: Method, path: string, body?: unknown): Promise<Response> {
  const headers: Record<string, string> = { "X-Portal": portal };
  if (method !== "GET") headers["X-CSRF-Token"] = csrfToken;
  const isFile = body instanceof FormData; // the browser writes its content type itself
  if (body !== undefined && !isFile) headers["Content-Type"] = "application/json";
  try {
    return await fetch(ADDRESS + path, {
      method,
      headers,
      body: isFile ? body : JSON.stringify(body),
      credentials: "same-origin",
    });
  } catch {
    throw new ApiError(0, "offline", OFFLINE);
  }
}

async function readError(answer: Response): Promise<ApiError> {
  try {
    const { error } = (await answer.json()) as { error: ErrorBody };
    return new ApiError(answer.status, error.code, error.message, error.fields ?? {});
  } catch {
    return new ApiError(answer.status, "server_error", BROKEN); // for example from a proxy
  }
}

/** One refresh for all requests that wait, because each refresh token works only once. */
function refresh(): Promise<boolean> {
  refreshing ??= (async () => {
    const answer = await send("POST", "/auth/refresh");
    if (answer.ok) keepSession((await answer.json()) as Session);
    else if (answer.status !== 401) throw await readError(answer); // a fault is not a logout
    return answer.ok;
  })().finally(() => {
    refreshing = null;
  });
  return refreshing;
}

// Before the login is complete there is nothing to refresh.
const isLoginStep = (path: string) => /^\/auth\/(login|otp|refresh|logout)/.test(path);

async function request(method: Method, path: string, body?: unknown): Promise<Response> {
  let answer = await send(method, path, body);
  if (answer.status === 401 && !isLoginStep(path)) {
    if (await refresh()) answer = await send(method, path, body);
    if (answer.status === 401) onLoggedOut();
  }
  if (!answer.ok) throw await readError(answer);
  return answer;
}

async function call<T>(method: Method, path: string, body?: unknown): Promise<T> {
  const answer = await request(method, path, body);
  return (answer.status === 204 ? undefined : await answer.json()) as T;
}

/** Every page of a list, for a menu with all choices. */
async function all<T>(path: string): Promise<T[]> {
  const items: T[] = [];
  for (let page = 1; ; page++) {
    const sign = path.includes("?") ? "&" : "?";
    const next = await call<Page<T>>("GET", `${path}${sign}page_size=100&page=${page}`);
    items.push(...next.items);
    if (!next.items.length || items.length >= next.total) return items;
  }
}

/** Saves a file. A plain link cannot do it, because it would not say which portal asks. */
async function download(path: string, name: string): Promise<void> {
  saveFile(await (await request("GET", path)).blob(), name);
}

export function saveFile(content: Blob, name: string): void {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(content);
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 60_000);
}

/** The filters that are set, as the end of an address. */
export function query(filters: Record<string, string | number | undefined>): string {
  const set = Object.entries(filters).filter(([, value]) => value !== undefined && value !== "");
  return set.length ? `?${new URLSearchParams(set.map(([name, value]) => [name, String(value)]))}` : "";
}

export const api = {
  get: <T>(path: string) => call<T>("GET", path),
  all,
  download,
  post: <T = void>(path: string, body?: unknown) => call<T>("POST", path, body),
  patch: <T>(path: string, body: unknown) => call<T>("PATCH", path, body),
  delete: (path: string) => call<void>("DELETE", path),
};

/** A text that can be shown to the user for any error, with what is wrong in each field. */
export function errorText(error: unknown): string {
  if (!(error instanceof ApiError)) return BROKEN;
  const details = Object.values(error.fields).map((text) => text.replace(/^Value error, /, ""));
  return [error.message, ...new Set(details)].join(" ");
}
