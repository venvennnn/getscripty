"use client";

import { FormEvent, useEffect, useState } from "react";

import { ApiError, api } from "@/lib/api";
import type { Me, Member, Thresholds } from "@/lib/types";

export default function SettingsPage() {
  const [me, setMe] = useState<Me | null>(null);
  const [members, setMembers] = useState<Member[]>([]);
  const [thresholds, setThresholds] = useState<Thresholds | null>(null);
  const [name, setName] = useState("");
  const [training, setTraining] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  useEffect(() => {
    let cancelled = false;
    api<Me>("/v1/me")
      .then(async (body) => {
        if (cancelled) {
          return;
        }
        setMe(body);
        const workspace = body.workspaces[0];
        if (!workspace) {
          return;
        }
        setName(workspace.name);
        setTraining(workspace.training_opt_in);
        const [nextMembers, nextThresholds] = await Promise.all([
          api<Member[]>(`/v1/workspaces/${workspace.id}/members`),
          api<Thresholds>("/v1/config/thresholds"),
        ]);
        if (!cancelled) {
          setMembers(nextMembers);
          setThresholds(nextThresholds);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Could not load settings.");
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    const workspace = me?.workspaces[0];
    if (!workspace) {
      return;
    }
    setPending(true);
    setError(null);
    setSaved(null);
    try {
      await api(`/v1/workspaces/${workspace.id}`, {
        method: "PATCH",
        body: JSON.stringify({ name, training_opt_in: training }),
      });
      setSaved("Saved.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save settings.");
    } finally {
      setPending(false);
    }
  }

  if (error && !me) {
    return (
      <p role="alert" className="panel px-6 py-5 text-critical-text">
        {error}
      </p>
    );
  }
  if (!me) {
    return <p className="panel px-6 py-5 text-muted">Loading settings…</p>;
  }
  const workspace = me.workspaces[0];

  return (
    <div className="space-y-6">
      <section className="panel px-6 py-6 sm:px-8">
        <h1 className="font-display text-4xl">Settings</h1>
        <p className="mt-2 text-sm text-muted">
          Plan: {workspace?.plan ?? "not available yet"}. Prices are not listed.
        </p>
        <form onSubmit={onSubmit} className="mt-6 space-y-4">
          <label className="block text-sm font-medium" htmlFor="workspace-name">
            Workspace name
            <input
              id="workspace-name"
              value={name}
              onChange={(event) => setName(event.target.value)}
              className="mt-2 w-full min-h-11 rounded-2xl border border-line bg-white/80 px-3"
            />
          </label>
          <label className="flex min-h-11 items-start gap-3 text-sm">
            <input
              type="checkbox"
              className="mt-1"
              checked={training}
              onChange={(event) => setTraining(event.target.checked)}
            />
            <span>
              Allow videos from this workspace to be used for training. This is off unless you turn
              it on. Milestone 1 stores the choice and does not train on anything.
            </span>
          </label>
          <button
            type="submit"
            disabled={pending || workspace?.role !== "owner"}
            className="inline-flex min-h-11 items-center rounded-full bg-ink px-5 font-medium text-white disabled:opacity-60"
          >
            {pending ? "Saving…" : "Save"}
          </button>
          {workspace?.role !== "owner" ? (
            <p className="text-sm text-muted">Only the workspace owner can change these.</p>
          ) : null}
        </form>
        {saved ? <p className="mt-3 text-sm text-pass-text">{saved}</p> : null}
        {error ? (
          <p role="alert" className="mt-3 text-sm text-critical-text">
            {error}
          </p>
        ) : null}
      </section>

      <section className="panel px-6 py-6 sm:px-8">
        <h2 className="font-display text-2xl">Members</h2>
        <ul className="mt-3 space-y-2 text-sm">
          {members.map((member) => (
            <li key={member.user_id} className="flex min-h-11 items-center justify-between gap-3">
              <span>{member.email}</span>
              <span className="text-muted">{member.role}</span>
            </li>
          ))}
        </ul>
        <p className="mt-3 text-sm text-muted">Inviting teammates is not available yet.</p>
      </section>

      <section className="panel px-6 py-6 sm:px-8">
        <h2 className="font-display text-2xl">Thresholds</h2>
        {thresholds ? (
          <p className="mt-3 text-sm leading-relaxed text-muted">
            {thresholds.calibrated
              ? `Calibrated. Eval run ${thresholds.eval_run_id ?? "missing id"}.`
              : "Uncalibrated. Threshold editing is not available yet, and these placeholders are not applied to scans."}
          </p>
        ) : (
          <p className="mt-3 text-sm text-muted">Loading thresholds…</p>
        )}
        <p className="mt-3 text-sm text-muted">
          Generator template editing is not available yet. Templates without a last-verified date
          show as unverified on a scan.
        </p>
      </section>
    </div>
  );
}
