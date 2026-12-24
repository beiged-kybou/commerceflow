/** The only place that talks to the backend. */

import { readToken, saveToken } from "./session";

const BASE_PATH = "/api/v1";
const UNAUTHORIZED = 401;

interface ErrorDetail {
  code: string;
  message: string;
  field: string | null;
}

/** A list together with the number of records it was cut from. */
export interface Page<Item> {
  items: Item[];
  total: number;
}

export type Query = Record<string, string | number | undefined>;

/** A request the backend refused, with a message fit to show. */
export class ApiError extends Error {
  constructor(readonly details: ErrorDetail[]) {
    super(details.map(({ field, message }) => (field ? `${field}: ${message}` : message)).join(" "));
  }
}

/** Builds a path with its query, leaving out empty values. */
export function withQuery(path: string, query: Query = {}): string {
  const entries = Object.entries(query).filter(([, value]) => value !== undefined && value !== "");
  if (entries.length === 0) return path;
  return `${path}?${new URLSearchParams(entries.map(([key, value]) => [key, String(value)]))}`;
}

/** Turns a failed response into an ApiError, even if its body is not JSON. */
async function toApiError(response: Response): Promise<ApiError> {
  const body = await response.json().catch(() => null);
  const fallback = { code: "unavailable", message: "The server did not answer properly.", field: null };
  return new ApiError(body?.errors ?? [fallback]);
}

/** Sends a request with the login token and checks that it succeeded. */
async function request(path: string, init: RequestInit = {}): Promise<Response> {
  const headers = new Headers(init.headers);
  const token = readToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const response = await fetch(BASE_PATH + path, { ...init, headers });
  if (response.ok) return response;
  if (response.status === UNAUTHORIZED) saveToken(null);
  throw await toApiError(response);
}

/** Loads one record or report. */
export async function getOne<Data>(path: string): Promise<Data> {
  return (await (await request(path)).json()).data;
}

/** Loads one page of a list. */
export async function getPage<Item>(path: string): Promise<Page<Item>> {
  const { data, meta } = await (await request(path)).json();
  return { items: data, total: meta.total };
}

/** Sends JSON or a form and returns the resulting record. */
export async function send<Data>(
  method: "POST" | "PATCH",
  path: string,
  body?: object,
  headers: Record<string, string> = {},
): Promise<Data> {
  const isForm = body instanceof FormData;
  const response = await request(path, {
    method,
    headers: isForm ? headers : { "Content-Type": "application/json", ...headers },
    body: isForm ? body : JSON.stringify(body ?? {}),
  });
  return (await response.json()).data;
}

/** Downloads a file and hands it to the browser under the given name. */
export async function download(path: string, filename: string): Promise<void> {
  const url = URL.createObjectURL(await (await request(path)).blob());
  const link = Object.assign(document.createElement("a"), { href: url, download: filename });
  link.click();
  URL.revokeObjectURL(url);
}
