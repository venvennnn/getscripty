"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";

import { api } from "@/lib/api";
import { formatWhen, statusLabel } from "@/lib/labels";
import type { Scan } from "@/lib/types";

const TERMINAL = new Set(["finished", "failed"]);

export default function ScanPage() {
  const params = useParams<{ id: string }>();
  const [scan, setScan] = useState<Scan | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    let timer = 0;

    async function tick() {
      try {
        const body = await api<Scan>(`/v1/scans/${params.id}`);
        if (cancelled) {
          return;
        }
        setScan(body);
        if (!TERMINAL.has(body.status)) {
          timer = window.setTimeout(() => void tick(), 2000);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Could not load the scan.");
        }
      }
    }

    void tick();
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [params.id]);

  if (error) {
    return (
      <p role="alert" className="panel px-6 py-5 text-critical-text">
        {error}
      </p>
    );
  }
  if (!scan) {
    return <p className="panel px-6 py-5 text-muted">Loading scan…</p>;
  }

  return (
    <div className="space-y-6">
      <section className="panel px-6 py-6 sm:px-8" aria-live="polite">
        <p className="text-sm text-muted">{scan.video.filename ?? "Video"}</p>
        <h1 className="mt-2 font-display text-5xl">{statusLabel(scan.status)}</h1>
        <p className="mt-3 max-w-2xl leading-relaxed">{scan.summary}</p>
        <dl className="mt-6 grid gap-4 sm:grid-cols-3">
          <div>
            <dt className="text-sm text-muted">Verdict</dt>
            <dd className="mt-1 font-medium">
              {scan.verdict ? scan.verdict.decision : "Not available yet"}
            </dd>
          </div>
          <div>
            <dt className="text-sm text-muted">Cost</dt>
            <dd className="mt-1 font-medium">
              {scan.cost_estimate ? (
                <pre className="whitespace-pre-wrap font-mono text-xs">
                  {JSON.stringify(scan.cost_estimate)}
                </pre>
              ) : (
                "Not available yet"
              )}
            </dd>
          </div>
          <div>
            <dt className="text-sm text-muted">Duration</dt>
            <dd className="mt-1 font-medium">
              {scan.video.duration_ms === null
                ? "Not available yet"
                : `${scan.video.duration_ms} ms`}
            </dd>
          </div>
        </dl>
        {scan.flags_note ? <p className="mt-4 text-sm text-muted">{scan.flags_note}</p> : null}
        {scan.preflight_note ? (
          <p className="mt-2 text-sm text-muted">{scan.preflight_note}</p>
        ) : null}
        {scan.flags.length > 0 ? (
          <p className="mt-4 text-sm">
            {scan.flags.length} flag{scan.flags.length === 1 ? "" : "s"} recorded.
          </p>
        ) : null}
      </section>

      <section className="panel px-6 py-6 sm:px-8">
        <h2 className="font-display text-2xl">Stages</h2>
        <ol className="mt-4 space-y-3">
          {scan.stages.map((stage) => {
            const started = formatWhen(stage.started_at);
            const finished = formatWhen(stage.finished_at);
            return (
              <li key={stage.id} className="rounded-2xl border border-line bg-white/50 px-4 py-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="font-medium">{stage.label}</p>
                  <span className="rounded-full bg-chip px-3 py-1 text-xs font-medium text-chip-text">
                    {statusLabel(stage.status)}
                  </span>
                </div>
                <p className="mt-2 text-sm text-muted">{stage.message}</p>
                <p className="mt-2 font-mono text-xs text-subtle">
                  implementation: {stage.model_versions.implementation}
                  {stage.reused ? " · reused" : ""}
                  {started ? ` · started ${started}` : ""}
                  {finished ? ` · finished ${finished}` : ""}
                </p>
              </li>
            );
          })}
        </ol>
      </section>

      {scan.destinations.length > 0 ? (
        <section className="panel px-6 py-6 sm:px-8">
          <h2 className="font-display text-2xl">Destinations</h2>
          <ul className="mt-3 space-y-2 text-sm">
            {scan.destinations.map((destination) => (
              <li key={destination.id} className="flex min-h-11 items-center gap-3">
                <span>{destination.label}</span>
                {destination.unverified ? (
                  <span className="rounded-full bg-warning-bg px-2 py-1 text-xs font-medium text-warning-text">
                    Unverified rule
                  </span>
                ) : null}
              </li>
            ))}
          </ul>
        </section>
      ) : null}
    </div>
  );
}
