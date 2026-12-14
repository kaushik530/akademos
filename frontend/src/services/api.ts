import { clearSession, getToken } from "./session";

/**
 * The single HTTP client for the Akademos frontend.
 * Base URL comes from VITE_API_URL so pages never hardcode an origin.
 */
const configuredBase = (import.meta.env.VITE_API_URL as string | undefined)?.trim();
export const API_BASE_URL = (configuredBase || "http://127.0.0.1:8000").replace(/\/+$/, "");

/** A failed API call. `status` is 0 when the backend could not be reached. */
export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

type UnauthorizedHandler = () => void;
let unauthorizedHandler: UnauthorizedHandler | null = null;

/**
 * Registered by the auth provider. Called once per rejected protected request
 * so an expired/invalid token leaves the learner on the login page.
 */
export function setUnauthorizedHandler(handler: UnauthorizedHandler | null): void {
  unauthorizedHandler = handler;
}

export type RequestOptions = {
  method?: "GET" | "POST" | "PUT";
  body?: unknown;
  /** Attach the stored bearer token (default true). */
  auth?: boolean;
  signal?: AbortSignal;
};

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function detailMessage(payload: unknown): string | null {
  if (typeof payload === "string") return payload.trim() || null;
  if (!isRecord(payload)) return null;

  const detail = payload.detail;
  if (typeof detail === "string") return detail.trim() || null;

  // FastAPI request validation errors: [{ loc, msg, type }, ...]
  if (Array.isArray(detail)) {
    const messages = detail
      .map((item) => {
        if (typeof item === "string") return item;
        if (isRecord(item) && typeof item.msg === "string") return item.msg;
        return "";
      })
      .map((message) => message.trim())
      .filter(Boolean);
    if (messages.length > 0) return messages.join(" ");
  }
  return null;
}

function statusMessage(status: number): string {
  switch (status) {
    case 400:
      return "The server rejected that request. Check your answer and try again.";
    case 401:
      return "Your session is no longer valid. Please log in again.";
    case 403:
      return "You are not allowed to perform that action.";
    case 404:
      return "The requested resource is no longer available.";
    case 409:
      return "That request conflicts with what the server already has.";
    case 422:
      return "Some of the submitted values were not accepted.";
    case 500:
      return "The Akademos API hit an unexpected error. Please try again.";
    default:
      return "The request failed. Please try again.";
  }
}

export function isAbortError(error: unknown): boolean {
  return error instanceof DOMException && error.name === "AbortError";
}

/** Human-readable message for any thrown value; never a fabricated success. */
export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) return error.message;
  if (error instanceof Error && error.message.trim()) return error.message;
  return "Something went wrong. Please try again.";
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = "GET", body, auth = true, signal } = options;

  const headers: Record<string, string> = { Accept: "application/json" };
  if (body !== undefined) headers["Content-Type"] = "application/json";

  let sentToken = false;
  if (auth) {
    const token = getToken();
    if (token) {
      headers.Authorization = `Bearer ${token}`;
      sentToken = true;
    }
  }

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      signal,
    });
  } catch (error) {
    if (isAbortError(error)) throw error;
    // Network failure / backend down: the token is kept so the learner can
    // retry once the API is reachable again.
    throw new ApiError(
      0,
      "Cannot reach the Akademos API. Check that the backend is running and try again.",
    );
  }

  const raw = await response.text();
  let payload: unknown = null;
  if (raw) {
    try {
      payload = JSON.parse(raw) as unknown;
    } catch {
      payload = raw;
    }
  }

  if (!response.ok) {
    // Only a 401 on a protected request invalidates the stored token. 5xx and
    // network failures keep it; a failed login is reported to the login page
    // without a global redirect.
    if (response.status === 401 && sentToken) {
      clearSession();
      unauthorizedHandler?.();
    }
    throw new ApiError(response.status, detailMessage(payload) || statusMessage(response.status));
  }

  return payload as T;
}

export const api = {
  get<T>(path: string, options: Omit<RequestOptions, "method" | "body"> = {}): Promise<T> {
    return request<T>(path, { ...options, method: "GET" });
  },
  post<T>(path: string, body: unknown, options: Omit<RequestOptions, "method" | "body"> = {}): Promise<T> {
    return request<T>(path, { ...options, method: "POST", body });
  },
  put<T>(path: string, body: unknown, options: Omit<RequestOptions, "method" | "body"> = {}): Promise<T> {
    return request<T>(path, { ...options, method: "PUT", body });
  },
};
