import { NextResponse } from "next/server";
import { BACKEND_URL, isSameOrigin, setTokens } from "@/lib/server/backend";

export async function POST(request) {
  if (!isSameOrigin(request)) return NextResponse.json({ detail: "Bad origin" }, { status: 403 });
  let body;
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ detail: "Invalid request" }, { status: 400 });
  }
  const res = await fetch(`${BACKEND_URL}/api/v1/auth/login/`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-Forwarded-For": request.headers.get("x-forwarded-for") || "",
    },
    body: JSON.stringify({ username: String(body.username || ""), password: String(body.password || "") }),
    cache: "no-store",
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = res.status === 429 ? "too_many_attempts" : "invalid_credentials";
    return NextResponse.json({ detail }, { status: res.status === 429 ? 429 : 401 });
  }
  const me = await fetch(`${BACKEND_URL}/api/v1/auth/me/`, {
    headers: { Authorization: `Bearer ${data.access}` },
    cache: "no-store",
  }).then((r) => r.json());
  return setTokens(NextResponse.json({ user: me }), data);
}
