import { NextResponse } from "next/server";

// Send signed-out visitors to the login page before any app page renders.
export function proxy(request) {
  const signedIn = request.cookies.has("ec_refresh");
  const { pathname } = request.nextUrl;
  if (!signedIn && pathname !== "/login") {
    return NextResponse.redirect(new URL("/login", request.url));
  }
  if (signedIn && pathname === "/login") {
    return NextResponse.redirect(new URL("/dashboard", request.url));
  }
  return NextResponse.next();
}

export const config = {
  matcher: ["/((?!api|_next/static|_next/image|favicon.ico|.*\\.(?:png|svg|jpg|ico)$).*)"],
};
