"use client";

import Link from "next/link";
import { FormEvent, Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";

import { ApiError, api } from "@/lib/api";
import type { Generator, Inspection, Platform, Project, Scan } from "@/lib/types";
import { uploadAsset } from "@/lib/upload";

function NewScanForm() {
  const params = useSearchParams();
  const router = useRouter();
  const presetProject = params.get("project");
  const [projects, setProjects] = useState<Project[]>([]);
  const [projectId, setProjectId] = useState(presetProject ?? "");
  const [inspection, setInspection] = useState<Inspection | null>(null);
  const [platforms, setPlatforms] = useState<Platform[]>([]);
  const [generators, setGenerators] = useState<Generator[]>([]);
  const [layers, setLayers] = useState<string[]>([]);
  const [presetId, setPresetId] = useState<string | null>(null);
  const [destinations, setDestinations] = useState<string[]>([]);
  const [generator, setGenerator] = useState("");
  const [video, setVideo] = useState<File | null>(null);
  const [reference, setReference] = useState<File | null>(null);
  const [photos, setPhotos] = useState<File[]>([]);
  const [scriptText, setScriptText] = useState("");
  const [briefText, setBriefText] = useState("");
  const [step, setStep] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  useEffect(() => {
    let cancelled = false;
    Promise.all([
      api<Project[]>("/v1/projects"),
      api<Inspection>("/v1/config/inspection"),
      api<Platform[]>("/v1/config/platforms"),
      api<Generator[]>("/v1/config/generators"),
    ])
      .then(([nextProjects, nextInspection, nextPlatforms, nextGenerators]) => {
        if (cancelled) {
          return;
        }
        setProjects(nextProjects);
        setInspection(nextInspection);
        setPlatforms(nextPlatforms);
        setGenerators(nextGenerators);
        const initial = nextInspection.presets[0];
        if (initial) {
          setPresetId(initial.id);
          setLayers(initial.layers);
        }
        if (!presetProject && nextProjects[0]) {
          setProjectId(nextProjects[0].id);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Could not load the scan form.");
        }
      });
    return () => {
      cancelled = true;
    };
  }, [presetProject]);

  function toggle(list: string[], value: string, checked: boolean): string[] {
    if (checked) {
      return list.includes(value) ? list : [...list, value];
    }
    return list.filter((item) => item !== value);
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (!video) {
      setError("Choose a video.");
      return;
    }
    if (!projectId) {
      setError("Choose a project.");
      return;
    }
    if (layers.length === 0) {
      setError("Choose at least one inspection layer.");
      return;
    }
    setPending(true);
    setError(null);
    try {
      setStep("Uploading the video");
      const videoAssetId = await uploadAsset(video, "video");
      let scriptAssetId: string | null = null;
      let briefAssetId: string | null = null;
      let referenceAssetId: string | null = null;
      const photoIds: string[] = [];
      if (scriptText.trim()) {
        setStep("Uploading the script");
        scriptAssetId = await uploadAsset(
          new File([scriptText], "script.txt", { type: "text/plain" }),
          "script",
        );
      }
      if (briefText.trim()) {
        setStep("Uploading the brief");
        briefAssetId = await uploadAsset(
          new File([briefText], "brief.txt", { type: "text/plain" }),
          "brief",
        );
      }
      if (reference) {
        setStep("Uploading the reference image");
        referenceAssetId = await uploadAsset(reference, "image");
      }
      for (const photo of photos) {
        setStep(`Uploading ${photo.name}`);
        photoIds.push(await uploadAsset(photo, "product_photo"));
      }
      setStep("Creating the video record");
      const createdVideo = await api<{ id: string }>("/v1/videos", {
        method: "POST",
        body: JSON.stringify({
          project_id: projectId,
          asset_id: videoAssetId,
          destinations,
        }),
      });
      setStep("Starting the scan");
      const scan = await api<Scan>("/v1/scans", {
        method: "POST",
        body: JSON.stringify({
          video_id: createdVideo.id,
          layers,
          generator_target: generator || null,
          script_asset_id: scriptAssetId,
          brief_asset_id: briefAssetId,
          reference_asset_ids: referenceAssetId ? [referenceAssetId] : [],
          product_photo_asset_ids: photoIds,
        }),
      });
      router.push(`/scans/${scan.id}`);
    } catch (err) {
      setError(
        err instanceof ApiError || err instanceof Error ? err.message : "The scan did not start.",
      );
      setPending(false);
      setStep(null);
    }
  }

  if (!inspection && !error) {
    return <p className="panel px-6 py-5 text-muted">Loading the scan form…</p>;
  }

  return (
    <form onSubmit={onSubmit} className="space-y-6">
      <section className="panel px-6 py-6 sm:px-8">
        <h1 className="font-display text-4xl">New scan</h1>
        <p className="mt-2 max-w-2xl text-sm leading-relaxed text-muted">
          The inspection layers below can be selected and are saved with the scan. They are not
          implemented yet, so every pipeline stage will say so. Nothing on this page shows sample
          findings.
        </p>
      </section>

      <section className="panel space-y-4 px-6 py-6 sm:px-8">
        <label className="block text-sm font-medium" htmlFor="project">
          Project
          <select
            id="project"
            value={projectId}
            onChange={(event) => setProjectId(event.target.value)}
            className="mt-2 w-full min-h-11 rounded-2xl border border-line bg-white/80 px-3"
          >
            {projects.length === 0 ? <option value="">No projects yet</option> : null}
            {projects.map((project) => (
              <option key={project.id} value={project.id}>
                {project.name}
              </option>
            ))}
          </select>
        </label>
        <label
          className="block cursor-pointer rounded-[22px] border border-dashed border-line bg-white/50 px-4 py-8 text-center"
          onDragOver={(event) => event.preventDefault()}
          onDrop={(event) => {
            event.preventDefault();
            const file = event.dataTransfer.files[0];
            if (file) {
              setVideo(file);
            }
          }}
        >
          <span className="block font-medium">Video</span>
          <span className="mt-1 block text-sm text-muted">
            {video ? `${video.name} · ${video.size} bytes` : "Choose a video, or drop it here."}
          </span>
          <input
            type="file"
            accept="video/mp4,video/quicktime,video/webm,video/x-matroska,.mp4,.mov,.webm,.mkv"
            className="mt-3 block w-full text-sm"
            onChange={(event) => setVideo(event.target.files?.[0] ?? null)}
          />
        </label>
      </section>

      <section className="panel space-y-4 px-6 py-6 sm:px-8">
        <h2 className="font-display text-2xl">Optional context</h2>
        <p className="text-sm text-muted">Saved with the scan. Not compared yet.</p>
        <label className="block text-sm font-medium" htmlFor="script">
          Script or voiceover text
          <textarea
            id="script"
            value={scriptText}
            onChange={(event) => setScriptText(event.target.value)}
            rows={4}
            className="mt-2 w-full rounded-2xl border border-line bg-white/80 px-3 py-2"
          />
        </label>
        <label className="block text-sm font-medium" htmlFor="brief">
          Brief
          <textarea
            id="brief"
            value={briefText}
            onChange={(event) => setBriefText(event.target.value)}
            rows={3}
            className="mt-2 w-full rounded-2xl border border-line bg-white/80 px-3 py-2"
          />
        </label>
        <label className="block text-sm font-medium">
          Reference image
          <input
            type="file"
            accept="image/png,image/jpeg,image/webp"
            className="mt-2 block w-full text-sm"
            onChange={(event) => setReference(event.target.files?.[0] ?? null)}
          />
        </label>
        <label className="block text-sm font-medium">
          Product photos
          <input
            type="file"
            accept="image/png,image/jpeg,image/webp"
            multiple
            className="mt-2 block w-full text-sm"
            onChange={(event) => setPhotos([...(event.target.files ?? [])])}
          />
        </label>
      </section>

      <section className="panel space-y-4 px-6 py-6 sm:px-8">
        <h2 className="font-display text-2xl">Destinations</h2>
        {platforms.length === 0 ? (
          <p className="text-sm text-muted">No platform rules are configured.</p>
        ) : null}
        <ul className="space-y-2">
          {platforms.map((platform) => (
            <li key={platform.id}>
              <label className="flex min-h-11 items-center gap-3 text-sm">
                <input
                  type="checkbox"
                  checked={destinations.includes(platform.id)}
                  onChange={(event) =>
                    setDestinations(toggle(destinations, platform.id, event.target.checked))
                  }
                />
                <span>{platform.label}</span>
                {platform.unverified ? (
                  <span className="rounded-full bg-warning-bg px-2 py-1 text-xs font-medium text-warning-text">
                    Unverified rule
                  </span>
                ) : null}
              </label>
            </li>
          ))}
        </ul>
        <label className="block text-sm font-medium" htmlFor="generator">
          Target generator
          <select
            id="generator"
            value={generator}
            onChange={(event) => setGenerator(event.target.value)}
            className="mt-2 w-full min-h-11 rounded-2xl border border-line bg-white/80 px-3"
          >
            <option value="">No generator target</option>
            {generators.map((item) => (
              <option key={item.id} value={item.id}>
                {item.label}
                {item.template_unverified ? " — template unverified" : ""}
              </option>
            ))}
          </select>
        </label>
      </section>

      <section className="panel space-y-4 px-6 py-6 sm:px-8">
        <h2 className="font-display text-2xl">Inspection layers</h2>
        <div className="flex flex-wrap gap-2">
          {inspection?.presets.map((preset) => (
            <button
              key={preset.id}
              type="button"
              onClick={() => {
                setPresetId(preset.id);
                setLayers(preset.layers);
              }}
              className={`inline-flex min-h-11 items-center rounded-full px-4 text-sm font-medium ${
                presetId === preset.id ? "bg-ink text-white" : "bg-chip text-chip-text"
              }`}
            >
              {preset.label}
            </button>
          ))}
        </div>
        {inspection?.presets.find((preset) => preset.id === presetId) ? (
          <p className="text-sm text-muted">
            {inspection.presets.find((preset) => preset.id === presetId)?.description}
          </p>
        ) : null}
        <ul className="space-y-2">
          {inspection?.layers.map((layer) => (
            <li key={layer.id}>
              <label className="flex min-h-11 items-center gap-3 text-sm">
                <input
                  type="checkbox"
                  checked={layers.includes(layer.id)}
                  onChange={(event) => {
                    setPresetId(null);
                    setLayers(toggle(layers, layer.id, event.target.checked));
                  }}
                />
                <span>
                  {layer.id} · {layer.title}
                </span>
                {!layer.implemented ? (
                  <span className="text-subtle">Not implemented yet</span>
                ) : null}
              </label>
            </li>
          ))}
        </ul>
        <h3 className="pt-2 text-sm font-medium text-muted">Coming later</h3>
        <ul className="space-y-2">
          {inspection?.coming_later.map((item) => (
            <li key={item.id}>
              <label className="flex min-h-11 items-center gap-3 text-sm text-subtle">
                <input type="checkbox" disabled />
                <span>{item.title}</span>
                <span>Coming later</span>
              </label>
            </li>
          ))}
        </ul>
      </section>

      {error ? (
        <p role="alert" className="panel px-6 py-4 text-sm text-critical-text">
          {error}
        </p>
      ) : null}
      {step ? <p className="px-2 text-sm text-muted">{step}</p> : null}
      {projects.length === 0 ? (
        <p className="text-sm text-muted">
          <Link href="/projects" className="underline">
            Create a project
          </Link>{" "}
          before starting a scan.
        </p>
      ) : null}
      <button
        type="submit"
        disabled={pending || projects.length === 0}
        className="inline-flex min-h-11 items-center rounded-full bg-ink px-5 font-medium text-white disabled:opacity-60"
      >
        {pending ? "Working…" : "Upload and run scan"}
      </button>
    </form>
  );
}

export default function NewScanPage() {
  return (
    <Suspense fallback={<p className="panel px-6 py-5 text-muted">Loading…</p>}>
      <NewScanForm />
    </Suspense>
  );
}
