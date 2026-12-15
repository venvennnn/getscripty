import Link from "next/link";

import { Wordmark } from "@/components/Mark";

export default function MarketingPage() {
  return (
    <div className="mx-auto flex min-h-screen w-full max-w-3xl flex-col justify-center px-4 py-16">
      <main id="main" className="panel px-8 py-10 sm:px-12">
        <Wordmark />
        <p className="mt-4 text-lg text-muted">Continuity QA for AI video.</p>
        <h1 className="mt-8 font-display text-5xl leading-tight text-ink">
          The script supervisor for an exported cut.
        </h1>
        <p className="mt-6 max-w-xl text-base leading-relaxed text-ink">
          On a film set, “scripty” is the nickname for the script supervisor, the crew member whose
          job is catching continuity errors. Scripty is named for that job.
        </p>
        <p className="mt-4 max-w-xl leading-relaxed text-muted">
          The product is being built to inspect an exported video, AI-generated or hybrid, for
          continuity, on-screen text, claim, and platform issues, and to show evidence for anything
          it flags. Those checks are not available yet.
        </p>
        <p className="mt-4 max-w-xl leading-relaxed text-muted">
          You can sign in, upload a video, and start a scan. Each pipeline stage reports what it
          actually did. Right now that report is that the stage is not implemented. The scan does
          not invent flags, scores, or a ship verdict.
        </p>
        <div className="mt-8 flex flex-wrap gap-3">
          <Link
            href="/sign-in"
            className="inline-flex min-h-11 items-center rounded-full bg-ink px-5 font-medium text-white"
          >
            Sign in
          </Link>
          <Link
            href="/projects"
            className="inline-flex min-h-11 items-center rounded-full border border-line bg-white/70 px-5 font-medium text-ink"
          >
            Open the app
          </Link>
        </div>
        <p className="mt-8 text-sm text-muted">Scripty · getscripty.tech</p>
      </main>
    </div>
  );
}
