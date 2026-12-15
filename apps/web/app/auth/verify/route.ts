import { NextResponse } from "next/server";

export async function GET(request: Request) {
  const url = new URL(request.url);
  const token = url.searchParams.get("token");
  if (!token) {
    return NextResponse.redirect(new URL("/sign-in?error=missing", url));
  }
  const api = process.env.API_URL ?? "http://127.0.0.1:8000";
  let payload: { token?: string };
  try {
    const response = await fetch(`${api}/v1/auth/verify`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ token }),
      cache: "no-store",
    });
    if (!response.ok) {
      return NextResponse.redirect(new URL("/sign-in?error=invalid", url));
    }
    payload = (await response.json()) as { token?: string };
  } catch {
    return NextResponse.redirect(new URL("/sign-in?error=invalid", url));
  }
  if (!payload.token) {
    return NextResponse.redirect(new URL("/sign-in?error=invalid", url));
  }
  const redirect = NextResponse.redirect(new URL("/projects", url));
  redirect.cookies.set("scripty_session", payload.token, {
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV === "production",
    path: "/",
    maxAge: 60 * 60 * 24 * 30,
  });
  return redirect;
}
