"use client";

import { FormEvent, Suspense, useState } from "react";
import { useSearchParams } from "next/navigation";

import { Wordmark } from "@/components/Mark";
import { ApiError, api } from "@/lib/api";

function SignInForm() {
  const params = useSearchParams();
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [devLink, setDevLink] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(
    params.get("error") ? "That sign-in link is not valid. Request a new one." : null,
  );
  const [pending, setPending] = useState(false);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setPending(true);
    setError(null);
    setDevLink(null);
    setMessage(null);
    try {
      const body = await api<{ message: string; dev_magic_link?: string }>("/v1/auth/request", {
        method: "POST",
        body: JSON.stringify({ email }),
      });
      setMessage(body.message);
      if (body.dev_magic_link) {
        setDevLink(body.dev_magic_link);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not request a sign-in link.");
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="mx-auto flex min-h-screen w-full max-w-lg flex-col justify-center px-4 py-16">
      <main id="main" className="panel px-8 py-10">
        <Wordmark />
        <p className="mt-3 text-muted">Continuity QA for AI video.</p>
        <h1 className="mt-8 font-display text-4xl">Sign in</h1>
        <p className="mt-3 text-sm leading-relaxed text-muted">
          We email you a link. There is no password. In local development, with the console mailer,
          the link is also shown here because no mail server is configured.
        </p>
        <form onSubmit={onSubmit} className="mt-6 space-y-4">
          <label className="block text-sm font-medium" htmlFor="email">
            Email
            <input
              id="email"
              name="email"
              type="email"
              autoComplete="email"
              required
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              className="mt-2 w-full min-h-11 rounded-2xl border border-line bg-white/80 px-3"
            />
          </label>
          <button
            type="submit"
            disabled={pending}
            className="inline-flex min-h-11 items-center rounded-full bg-ink px-5 font-medium text-white disabled:opacity-60"
          >
            {pending ? "Sending…" : "Email me a link"}
          </button>
        </form>
        {error ? (
          <p role="alert" className="mt-4 text-sm text-critical-text">
            {error}
          </p>
        ) : null}
        {message ? <p className="mt-4 text-sm text-ink">{message}</p> : null}
        {devLink ? (
          <div className="mt-4 rounded-2xl bg-chip px-4 py-3 text-sm text-chip-text">
            <p className="font-medium">Development only. Email delivery is not configured.</p>
            <a className="mt-2 inline-flex min-h-11 items-center underline" href={devLink}>
              Open the sign-in link
            </a>
          </div>
        ) : null}
      </main>
    </div>
  );
}

export default function SignInPage() {
  return (
    <Suspense fallback={<p className="px-4 py-16 text-muted">Loading…</p>}>
      <SignInForm />
    </Suspense>
  );
}
