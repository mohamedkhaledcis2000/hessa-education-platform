// Mobile-number sign-in for the web: request → verify → select.
// The final step stores the tokens in httpOnly cookies; the browser never sees them.
import { NextResponse } from "next/server";
import { BACKEND_URL, isSameOrigin, setTokens } from "@/lib/server/backend";

const STEPS = new Set(["request", "verify", "select"]);

export async function POST(request, { params }) {
  const { step } = await params;
  if (!STEPS.has(step)) return NextResponse.json({ detail: "Not found" }, { status: 404 });
  if (!isSameOrigin(request)) return NextResponse.json({ detail: "Bad origin" }, { status: 403 });
  let body;
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ detail: "Invalid request" }, { status: 400 });
  }
  const allowed = { request: ["phone"], verify: ["phone", "code"], select: ["ticket", "account"] }[step];
  const clean = Object.fromEntries(allowed.map((k) => [k, body?.[k] == null ? "" : String(body[k])]));

  const res = await fetch(`${BACKEND_URL}/api/v1/auth/otp/${step}/`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Forwarded-For": request.headers.get("x-forwarded-for") || "" },
    body: JSON.stringify(clean),
    cache: "no-store",
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    return NextResponse.json({ detail: res.status === 429 ? "too_many_attempts" : data.detail || "error", ...data }, { status: res.status });
  }
  if (step === "select") {
    return setTokens(NextResponse.json({ user: data.user }), data);
  }
  return NextResponse.json(data);
}
