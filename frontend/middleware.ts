import { NextRequest, NextResponse } from "next/server";
// This early check avoids streaming a 200 for clearly anonymous requests. The
// server component and backend still validate the session; a cookie is not authorization.
export function middleware(request: NextRequest) {
  if (!request.cookies.has("codezy_session")) return NextResponse.redirect(new URL("/login", request.url));
  return NextResponse.next();
}
export const config = { matcher: ["/dashboard/:path*", "/learn/:path*", "/admin/:path*"] };
