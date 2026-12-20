// Server-only helpers for talking to the Django API.
// Tokens live in httpOnly cookies, so page JavaScript can never read them
// (an XSS bug cannot steal a session).
import "server-only";

export const BACKEND_URL = (process.env.BACKEND_URL || "http://localhost:8000").replace(/\/$/, "");
export const ACCESS_COOKIE = "ec_access";
export const REFRESH_COOKIE = "ec_refresh";

const secure = process.env.NODE_ENV === "production";

export function cookieOptions(maxAgeSeconds) {
  return {
    httpOnly: true,
    secure,
    sameSite: "strict",
    path: "/",
    maxAge: maxAgeSeconds,
  };
}

export function setTokens(response, { access, refresh }) {
  if (access) response.cookies.set(ACCESS_COOKIE, access, cookieOptions(60 * 15));
  if (refresh) response.cookies.set(REFRESH_COOKIE, refresh, cookieOptions(60 * 60 * 24 * 7));
  return response;
}

export function clearTokens(response) {
  response.cookies.set(ACCESS_COOKIE, "", cookieOptions(0));
  response.cookies.set(REFRESH_COOKIE, "", cookieOptions(0));
  return response;
}

// Blocks cross-site form posts: state-changing requests must come from our own origin.
export function isSameOrigin(request) {
  const origin = request.headers.get("origin");
  if (!origin) return request.method === "GET" || request.method === "HEAD";
  const host = request.headers.get("x-forwarded-host") || request.headers.get("host");
  try {
    return new URL(origin).host === host;
  } catch {
    return false;
  }
}

export async function refreshAccess(refresh) {
  if (!refresh) return null;
  const res = await fetch(`${BACKEND_URL}/api/v1/auth/refresh/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh }),
    cache: "no-store",
  });
  if (!res.ok) return null;
  return res.json(); // { access, refresh } (refresh tokens rotate)
}
