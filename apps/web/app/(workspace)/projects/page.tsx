"use client";

import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";

import { ApiError, api } from "@/lib/api";
import type { Project } from "@/lib/types";

export default function ProjectsPage() {
  const [projects, setProjects] = useState<Project[] | null>(null);
  const [name, setName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  async function load() {
    const rows = await api<Project[]>("/v1/projects");
    setProjects(rows);
  }

  useEffect(() => {
    load().catch((err: unknown) => {
      setError(err instanceof Error ? err.message : "Could not load projects.");
    });
  }, []);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setPending(true);
    setError(null);
    try {
      await api("/v1/projects", { method: "POST", body: JSON.stringify({ name }) });
      setName("");
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not create the project.");
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="space-y-6">
      <section className="panel px-6 py-6 sm:px-8">
        <h1 className="font-display text-4xl">Projects</h1>
        <p className="mt-2 max-w-xl text-sm text-muted">
          A project holds the videos you want checked. Creating one does not run a scan.
        </p>
        <form onSubmit={onSubmit} className="mt-5 flex flex-col gap-3 sm:flex-row">
          <label className="sr-only" htmlFor="project-name">
            Project name
          </label>
          <input
            id="project-name"
            value={name}
            onChange={(event) => setName(event.target.value)}
            required
            placeholder="Project name"
            className="min-h-11 flex-1 rounded-2xl border border-line bg-white/80 px-3"
          />
          <button
            type="submit"
            disabled={pending}
            className="inline-flex min-h-11 items-center justify-center rounded-full bg-ink px-5 font-medium text-white disabled:opacity-60"
          >
            {pending ? "Creating…" : "Create project"}
          </button>
        </form>
        {error ? (
          <p role="alert" className="mt-3 text-sm text-critical-text">
            {error}
          </p>
        ) : null}
      </section>
      <section className="panel px-6 py-6 sm:px-8">
        {projects === null ? <p className="text-muted">Loading projects…</p> : null}
        {projects && projects.length === 0 ? <p className="text-muted">No projects yet.</p> : null}
        <ul className="divide-y divide-line">
          {projects?.map((project) => (
            <li key={project.id}>
              <Link
                href={`/projects/${project.id}`}
                className="flex min-h-11 items-center justify-between gap-4 py-3"
              >
                <span className="font-medium">{project.name}</span>
                <span className="text-sm text-muted">
                  {project.video_count} {project.video_count === 1 ? "video" : "videos"}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
