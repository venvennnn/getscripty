import { NextResponse } from "next/server";

export async function POST(request: Request) {
  const header = request.headers.get("cookie") ?? "";
  const match = header.match(/(?:^|; )scripty_session=([^;]+)/);
  const token = match ? decodeURIComponent(match[1]) : "";
  const api = process.env.API_URL ?? "http://127.0.0.1:8000";
  if (token) {
    try {
      await fetch(`${api}/v1/auth/logout`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
        cache: "no-store",
      });
    } catch {
      // The browser cookie is cleared either way.
    }
  }
  const response = NextResponse.json({ ok: true });
  response.cookies.set("scripty_session", "", {
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV === "production",
    path: "/",
    maxAge: 0,
  });
  return response;
}
