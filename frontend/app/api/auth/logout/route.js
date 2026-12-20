import { NextResponse } from "next/server";
import { ACCESS_COOKIE, BACKEND_URL, REFRESH_COOKIE, clearTokens, isSameOrigin } from "@/lib/server/backend";

export async function POST(request) {
  if (!isSameOrigin(request)) return NextResponse.json({ detail: "Bad origin" }, { status: 403 });
  const refresh = request.cookies.get(REFRESH_COOKIE)?.value;
  const access = request.cookies.get(ACCESS_COOKIE)?.value;
  if (refresh) {
    // Blacklist the refresh token so a copied cookie stops working too.
    await fetch(`${BACKEND_URL}/api/v1/auth/logout/`, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...(access ? { Authorization: `Bearer ${access}` } : {}) },
      body: JSON.stringify({ refresh }),
      cache: "no-store",
    }).catch(() => {});
  }
  return clearTokens(NextResponse.json({ ok: true }));
}
