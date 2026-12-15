"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";

import { api } from "@/lib/api";
import { statusLabel } from "@/lib/labels";
import type { Project, VideoRow } from "@/lib/types";

export default function ProjectPage() {
  const params = useParams<{ id: string }>();
  const [project, setProject] = useState<Project | null>(null);
  const [videos, setVideos] = useState<VideoRow[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    Promise.all([
      api<Project>(`/v1/projects/${params.id}`),
      api<VideoRow[]>(`/v1/projects/${params.id}/videos`),
    ])
      .then(([nextProject, nextVideos]) => {
        if (!cancelled) {
          setProject(nextProject);
          setVideos(nextVideos);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Could not load the project.");
        }
      });
    return () => {
      cancelled = true;
    };
  }, [params.id]);

  if (error) {
    return (
      <p role="alert" className="panel px-6 py-5 text-critical-text">
        {error}
      </p>
    );
  }
  if (!project || !videos) {
    return <p className="panel px-6 py-5 text-muted">Loading project…</p>;
  }

  return (
    <div className="space-y-6">
      <section className="panel px-6 py-6 sm:px-8">
        <p className="text-sm text-muted">Project</p>
        <div className="mt-2 flex flex-wrap items-end justify-between gap-4">
          <h1 className="font-display text-4xl">{project.name}</h1>
          <Link
            href={`/scans/new?project=${project.id}`}
            className="inline-flex min-h-11 items-center rounded-full bg-ink px-5 font-medium text-white"
          >
            New scan
          </Link>
        </div>
      </section>
      <section className="panel px-6 py-6 sm:px-8">
        <h2 className="font-display text-2xl">Videos</h2>
        {videos.length === 0 ? (
          <p className="mt-3 text-muted">No videos yet. A scan starts from an uploaded file.</p>
        ) : (
          <ul className="mt-3 divide-y divide-line">
            {videos.map((video) => (
              <li key={video.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                <div>
                  <p className="font-medium">{video.filename ?? "Untitled video"}</p>
                  <p className="text-sm text-muted">
                    {statusLabel(video.status)}
                    {video.duration_ms === null ? " · Duration not available yet" : ""}
                  </p>
                </div>
                {video.latest_scan_id ? (
                  <Link
                    className="inline-flex min-h-11 items-center text-sm font-medium underline"
                    href={`/scans/${video.latest_scan_id}`}
                  >
                    {video.latest_scan_status ? statusLabel(video.latest_scan_status) : "Open scan"}
                  </Link>
                ) : (
                  <span className="text-sm text-muted">No scan yet</span>
                )}
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
