"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { Wordmark } from "@/components/Mark";
import { ApiError, api } from "@/lib/api";
import type { Me } from "@/lib/types";

export function AppShell({ children }: { children: React.ReactNode }) {
  const [me, setMe] = useState<Me | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    api<Me>("/v1/me")
      .then((body) => {
        if (!cancelled) {
          setMe(body);
        }
      })
      .catch((err: unknown) => {
        if (cancelled) {
          return;
        }
        if (err instanceof ApiError && err.status === 401) {
          window.location.href = "/sign-in";
          return;
        }
        setError(err instanceof Error ? err.message : "Could not load your account.");
      });
    return () => {
      cancelled = true;
    };
  }, []);

  async function signOut() {
    await fetch("/auth/logout", { method: "POST" });
    window.location.href = "/sign-in";
  }

  const workspace = me?.workspaces[0];

  return (
    <div className="mx-auto flex min-h-screen w-full max-w-5xl flex-col px-4 py-6">
      <header className="panel mb-6 flex flex-wrap items-center gap-x-6 gap-y-3 px-5 py-3">
        <Wordmark href="/projects" />
        <nav className="flex flex-wrap items-center gap-2 text-sm font-medium">
          <Link className="inline-flex min-h-11 items-center rounded-full px-3" href="/projects">
            Projects
          </Link>
          <Link className="inline-flex min-h-11 items-center rounded-full px-3" href="/settings">
            Settings
          </Link>
        </nav>
        <div className="ml-auto flex flex-wrap items-center gap-3 text-sm text-muted">
          {workspace ? <span>{workspace.name}</span> : null}
          {me ? <span>{me.user.email}</span> : null}
          <button
            type="button"
            onClick={() => void signOut()}
            className="inline-flex min-h-11 items-center rounded-full border border-line bg-white/70 px-4 font-medium text-ink"
          >
            Sign out
          </button>
        </div>
      </header>
      <main id="main" className="flex-1">
        {error ? (
          <p role="alert" className="panel px-6 py-5 text-critical-text">
            {error}
          </p>
        ) : null}
        {!me && !error ? <p className="panel px-6 py-5 text-muted">Loading account…</p> : null}
        {me ? children : null}
      </main>
    </div>
  );
}
