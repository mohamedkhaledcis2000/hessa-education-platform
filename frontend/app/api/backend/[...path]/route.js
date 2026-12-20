// Backend-for-frontend proxy: the browser calls /api/backend/<path>, this
// handler adds the Bearer token from the httpOnly cookie and forwards the
// request to Django. It refreshes an expired access token once, transparently.
import { NextResponse } from "next/server";
import {
  ACCESS_COOKIE, BACKEND_URL, REFRESH_COOKIE, clearTokens, isSameOrigin, refreshAccess, setTokens,
} from "@/lib/server/backend";

const SAFE_SEGMENT = /^[A-Za-z0-9._-]+$/;

async function forward(request, path, access, body) {
  const url = new URL(request.url);
  const target = `${BACKEND_URL}/api/v1/${path}/${url.search}`;
  const headers = { Accept: "application/json" };
  const type = request.headers.get("content-type");
  if (type) headers["Content-Type"] = type;
  if (access) headers.Authorization = `Bearer ${access}`;
  return fetch(target, { method: request.method, headers, body, cache: "no-store", redirect: "manual" });
}

async function handle(request, { params }) {
  const { path: segments } = await params;
  // Only plain path segments: no "..", no encoded slashes, no other hosts.
  if (!segments?.length || !segments.every((s) => SAFE_SEGMENT.test(s) && s !== "." && s !== "..")) {
    return NextResponse.json({ detail: "Not found" }, { status: 404 });
  }
  if (segments[0] === "auth" && segments[1] !== "me" && segments[1] !== "change-password") {
    return NextResponse.json({ detail: "Not found" }, { status: 404 });
  }
  if (!isSameOrigin(request)) return NextResponse.json({ detail: "Bad origin" }, { status: 403 });

  const path = segments.join("/");
  const body = ["GET", "HEAD"].includes(request.method) ? undefined : await request.arrayBuffer();
  let access = request.cookies.get(ACCESS_COOKIE)?.value;
  const refresh = request.cookies.get(REFRESH_COOKIE)?.value;
  let newTokens = null;

  if (!access && refresh) {
    newTokens = await refreshAccess(refresh);
    access = newTokens?.access;
  }
  let res = await forward(request, path, access, body);
  if (res.status === 401 && refresh && !newTokens) {
    newTokens = await refreshAccess(refresh);
    if (newTokens) res = await forward(request, path, newTokens.access, body);
  }

  const headers = { "Content-Type": res.headers.get("content-type") || "application/json", "Cache-Control": "no-store" };
  for (const h of ["content-disposition", "content-security-policy", "x-content-type-options"]) {
    const v = res.headers.get(h);
    if (v) headers[h] = v;
  }
  const out = new NextResponse(res.status === 204 ? null : await res.arrayBuffer(), { status: res.status, headers });
  if (newTokens) setTokens(out, newTokens);
  if (res.status === 401 && !newTokens) clearTokens(out);
  return out;
}

export { handle as GET, handle as POST, handle as PATCH, handle as PUT, handle as DELETE };
