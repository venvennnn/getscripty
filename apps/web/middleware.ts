import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

export function middleware(request: NextRequest) {
  const host = (request.headers.get("host") ?? "").split(":")[0];
  const siteHost = process.env.NEXT_PUBLIC_SITE_HOST;
  const appHost = process.env.NEXT_PUBLIC_APP_HOST;
  const appUrl = process.env.NEXT_PUBLIC_APP_URL;
  const { pathname } = request.nextUrl;

  if (siteHost && host === siteHost && pathname.startsWith("/app") && appUrl) {
    return NextResponse.redirect(appUrl);
  }

  const authed = Boolean(request.cookies.get("scripty_session")?.value);
  if (appHost && host === appHost && pathname === "/") {
    const url = request.nextUrl.clone();
    url.pathname = authed ? "/projects" : "/sign-in";
    return NextResponse.redirect(url);
  }

  if (/^\/(projects|scans|settings)(\/|$)/.test(pathname) && !authed) {
    const url = request.nextUrl.clone();
    url.pathname = "/sign-in";
    return NextResponse.redirect(url);
  }

  return NextResponse.next();
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|brand|bg|favicon.ico).*)"],
};
