"use client";

import { useCallback, useEffect, useState } from "react";

export class ApiError extends Error {
  constructor(status, data) {
    super(typeof data?.detail === "string" ? data.detail : flatten(data) || `HTTP ${status}`);
    this.status = status;
    this.data = data;
  }
}

function flatten(data) {
  if (!data || typeof data !== "object") return "";
  return Object.entries(data)
    .map(([k, v]) => `${k === "non_field_errors" || k === "detail" ? "" : k + ": "}${Array.isArray(v) ? v.join(" ") : typeof v === "object" ? flatten(v) : v}`)
    .join(" · ");
}

// All calls go through our own Next.js server (/api/backend/...), which adds
// the auth token from an httpOnly cookie. The browser never sees the token.
export async function api(path, { method = "GET", body, params } = {}) {
  const clean = path.replace(/^\/+|\/+$/g, "");
  const qs = params ? "?" + new URLSearchParams(Object.entries(params).filter(([, v]) => v !== "" && v != null)) : "";
  const isForm = typeof FormData !== "undefined" && body instanceof FormData;
  const res = await fetch(`/api/backend/${clean}${qs}`, {
    method,
    headers: body && !isForm ? { "Content-Type": "application/json" } : undefined,
    body: body ? (isForm ? body : JSON.stringify(body)) : undefined,
    credentials: "same-origin",
  });
  if (res.status === 401 && typeof window !== "undefined") {
    // Full page load on purpose: drops all in-memory state of the old session.
    // eslint-disable-next-line @next/next/no-location-assign-relative-destination
    window.location.href = "/login";
    throw new ApiError(401, {});
  }
  const data = res.status === 204 || res.status === 205 ? null : await res.json().catch(() => null);
  if (!res.ok) throw new ApiError(res.status, data);
  return data;
}

export const rows = (data) => (Array.isArray(data) ? data : data?.results ?? []);

// Small data hook: const { data, loading, error, reload } = useApi("students", { search })
export function useApi(path, params) {
  const key = path ? path + JSON.stringify(params || {}) : null;
  const [tick, setTick] = useState(0);
  const requestKey = key ? `${key}#${tick}` : null;
  const [state, setState] = useState({ key: null, data: null, error: null });

  useEffect(() => {
    if (!requestKey) return;
    let alive = true;
    api(path, { params })
      .then((data) => alive && setState({ key: requestKey, data, error: null }))
      .catch((error) => alive && setState({ key: requestKey, data: null, error }));
    return () => {
      alive = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [requestKey]);

  const reload = useCallback(() => setTick((n) => n + 1), []);
  const fresh = state.key === requestKey;
  // While a reload runs, keep showing the previous data instead of flashing a spinner.
  const loading = !!requestKey && !fresh && state.key?.split("#")[0] !== key;
  return { data: state.data, error: fresh ? state.error : null, loading, reload };
}
