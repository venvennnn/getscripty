# Scripty — continuity QA for AI-generated video

Product name: Scripty · Domain: getscripty.tech · Tagline: "Continuity QA for AI video."

Why the name: on film sets, "scripty" is the nickname for the script supervisor, the crew member whose job is catching continuity errors. Use this story in the landing page copy.

Build Milestone 1 first. Stop after each milestone, run the tests, and summarise what you did.

## 0. How to work (read first)

You are the lead engineer building Scripty (getscripty.tech), a web product that inspects AI-generated and hybrid videos for continuity, text, claim and compliance errors, shows evidence for each one, and outputs repair kits.

Working rules:

- Build in the milestones in §14, in order. Do not start a milestone until the previous one passes its acceptance checks. At the end of each milestone: run tests, run the linter, update README.md, and write a short summary of what was built, what is stubbed, and what is next.
- Never fabricate data or results. No hard-coded flags, scores, fake detections, or invented metrics anywhere in product code. If a model or service is not wired up yet, the UI must say "not available yet", not show sample output. Seed/demo data, if any, lives only in fixtures/, is clearly labelled as fixture data, and is never shown in production builds.
- Do not invent external facts. Platform ad rules, AI-disclosure requirements and generator prompt syntaxes change. Keep them in versioned config files (`config/platform_rules/*.yaml`, `config/generators/*.yaml`) with a `source_url` and `last_verified` field per rule. Ship them with TODO: verify placeholders where you are not certain, and surface "unverified rule" in the UI.
- Precision over recall. A QA tool dies from false positives. Every check has a configurable threshold, outputs a confidence, and must be calibrated on the eval set (§12) before it is switched on by default.
- Every flag carries evidence. No flag may be stored without: timestamps, the frames or text it is based on, the measured signal (e.g. cosine similarity values), the threshold used, and which model produced it.
- Keep heavy models behind interfaces (Detector, Embedder, Transcriber, OCR, VLM) so any of them can be swapped. No vendor lock-in for the VLM.
- Ask before adding any paid service, changing the stack in §4, or deleting files you did not create.

## 1. Product in one paragraph

Creators and agencies now stitch clips from several generators (Veo, Kling, Runway, Seedance, Luma, Pika), plus TTS voiceovers and editing tools. Errors slip through: a jacket changes material between shots, a product label warps into gibberish, the voiceover says "30% off" while the graphic says "20% off", subtitles lag the voice. Scripty sits on top of the finished or rough-cut video, finds these breaks, shows proof, says whether the ad is safe to ship, and gives a repair kit for each problem (clean anchor frame, fix prompt, corrected captions, SSML).

Primary customer (v1): AI ad agencies, UGC studios and e-commerce brands. They ship many versions of each ad, carry client and legal risk, and pay for review today. Solo creators get a limited free scan as a lead-in.

Our wedge: model-agnostic, post-hoc auditing of an exported video. Most consistency tools work at generation time inside one tool; we check the final cut, whatever made it.

## 2. Product principles

- Answer "Can we ship this?" with a clear verdict (Ship / Fix first / Blocked) and reasons, not just a score.
- Compliance and claim errors outrank cosmetic ones.
- Severity depends on what viewers notice: screen time, size in frame, whether it is on the main subject.
- Users can mark a flag "Intended" or "Not an error". This feedback is stored and used to tune thresholds per workspace. It is also our long-term data moat, so log it cleanly.
- Fit into existing review workflows (Frame.io / Premiere markers, shareable client review link), rather than asking agencies to change tools.

## 3. Scope

### In v1 (Milestones 1–5)

- Upload video (+ optional reference images, script/VO text, brief text, brand kit, product photos).
- Shot-boundary detection, audio extraction, word-level transcription.
- Check A — Entity & product lock: subject identity and product appearance stay consistent across shots (humans, animals, mascots, products), using class-agnostic segmentation + embeddings.
- Check B — On-screen text stability: signs, labels, packaging text, UI text that warps or changes across frames.
- Check C — VO ↔ captions ↔ script ↔ claims: caption lag/spelling, missing or extra lines vs script, numeric/offer contradictions between voice, on-screen text, script and brief.
- Check D — Platform pre-flight: per-destination checklist from config (aspect ratio, duration, caption safe zones, AI-disclosure label present where the rule requires it). Rules come from config only (§0.3).
- Check E — Lighting/colour jump at cuts: simple, robust version (colour-temperature and luminance-distribution shift between the last frames of shot N and the first frames of shot N+1).
- Evidence view, severity, verdict, "Intended"/"Not an error" feedback.
- Repair kits: anchor frame PNG, fix prompt (from generator templates in config), corrected SRT/VTT, SSML snippet.
- Exports: JSON report, PDF report, Frame.io/Premiere marker files.
- Batch view for a project; re-check a single replaced shot.
- Workspace accounts, projects, basic usage limits for the free tier.

### v1.1 (Milestone 6)

- Version consistency: compare a set of exports of the same ad (9:16 / 1:1 / 6 s / 15 s / languages). Offer, product, captions and claims must agree across versions.
- Regional-language support: dubbed VO vs its own subtitles for Hindi, Tamil, Telugu (and others WhisperX/OCR support well enough on the eval set).
- Product truth: OCR packaging in video vs uploaded product photos.
- Trademark/logo hallucination flag (logo detection vs a workspace allowlist).

### Explicitly NOT in v1

Physics/clipping detection, 180-degree rule, lens/grain matching, room-tone continuity, lip-sync scoring, 3D/depth geometry, auto-regeneration via generator APIs, Premiere/CapCut plugins, celebrity-likeness detection. Leave clean extension points; do not build them.

## 3a. Name, domain and branding

Brand name in UI, emails and docs: Scripty (capital S). The word "continuity" stays as a lower-case description of what it checks, never as the product name.

Domain: getscripty.tech (registered). Use these hosts, all set from env vars, never hard-coded:

- getscripty.tech → marketing landing page (Next.js, same app, route group `(marketing)`)
- app.getscripty.tech → the product (route group `(app)`; redirect getscripty.tech/app here)
- api.getscripty.tech → FastAPI
- review.getscripty.tech/`<token>` → read-only client review links
- docs.getscripty.tech → later; not in v1

Env vars: `NEXT_PUBLIC_SITE_URL=https://getscripty.tech`, `NEXT_PUBLIC_APP_URL=https://app.getscripty.tech`, `NEXT_PUBLIC_API_URL=https://api.getscripty.tech`, `REVIEW_BASE_URL=https://review.getscripty.tech`, `EMAIL_FROM="Scripty <hello@getscripty.tech>"`. Local dev uses localhost equivalents in `.env.example`.

CORS on the API allows only the app and review hosts (plus localhost in dev). Auth cookies scoped to `.getscripty.tech`.

In `docs/DEPLOY.md` (Milestone 5), list the DNS records to add at the registrar (Vercel records for the apex, app and review; a CNAME or A record for api pointing at the API host; SPF, DKIM and DMARC records for the email provider). Do not guess provider-specific values: leave placeholders and say where to copy each value from.

PDF reports, review links and the QA certificate carry "Checked by Scripty · getscripty.tech" in the footer.

Logo: a simple wordmark "Scripty" in Cormorant Garamond 600 with a small mark (a clapperboard-style slash or a script-supervisor's pencil tick). SVG in `apps/web/public/brand/`. Favicon from the same mark.

Python package names: `scripty_api`, `scripty_worker`. npm workspace names: `@scripty/web`. Docker images: `scripty-api`, `scripty-worker`.

Landing page (getscripty.tech, part of Milestone 5):

- Hero: "Catch the breaks before your viewers do." Sub-line explains: upload an AI-made ad or video, get every continuity, text and claim error with proof, a ship / fix / blocked verdict, and a repair kit for each fix.
- Sections: how it works (upload → check → fix), the five checks, the verdict + QA certificate for agencies, the "scripty" name story, pricing placeholder (no invented prices; read from config), sign-up CTA to app.getscripty.tech.
- No fake testimonials, logos, user counts or metrics. Leave clearly marked empty slots for real ones.
- Same design system as the app (painting background, frosted panels).

## 4. Stack

- Frontend: Next.js (App Router) + TypeScript + Tailwind, deployed on Vercel.
- API: Python 3.11, FastAPI, Pydantic v2. Postgres via SQLAlchemy + Alembic.
- Jobs: Redis + a worker queue (RQ or Celery; pick one and justify in README). Each pipeline stage is a separate, idempotent job keyed by `(video_id, stage, config_hash)` so reruns are cheap.
- GPU workers: Dockerised. Must run on a CPU-only machine for dev (slow, small models) and on a rented GPU (e.g. Modal or RunPod) in prod. Abstract this behind `workers/runtime.py` (implemented as `scripty_worker/runtime.py`).
- Storage: S3-compatible object storage (Cloudflare R2 or S3). Signed URLs only; nothing public.
- Auth: email magic link or OAuth via a standard library (e.g. Auth.js on the frontend, JWT verified by FastAPI). Workspaces with roles: owner, editor, reviewer, client-viewer.
- VLM: provider-agnostic interface with adapters for at least two providers (e.g. Anthropic and Google Gemini). Provider and model are set in env/config, never hard-coded.
- Tooling: uv or poetry for Python, pnpm for JS, ruff + mypy, eslint + prettier, pytest, playwright for a few E2E flows, GitHub Actions CI.

Open-source components (verify each licence before use; record it in `THIRD_PARTY.md`):

| Purpose | Default | Note |
| --- | --- | --- |
| Shot boundaries | PySceneDetect; TransNetV2 as optional upgrade | |
| Transcription + word alignment | WhisperX | |
| OCR | PaddleOCR | |
| Segmentation / tracking | SAM 2 | |
| Patch / region embeddings | DINOv2 (SigLIP as alternative) | |
| Face identity (optional) | InsightFace | Pretrained model weights may be restricted to non-commercial use. Check the licence; if restricted, use a commercially licensed alternative or rely on DINOv2 region embeddings. |
| Video I/O | ffmpeg, PyAV, OpenCV | |

## 5. Repository layout

```
apps/web/                 # Next.js frontend
services/api/             # FastAPI app
services/worker/          # pipeline jobs + model wrappers
  pipeline/               # stages: ingest, shots, audio, ocr, entities, checks, synth
  detectors/              # Detector/Embedder/OCR/Transcriber/VLM interfaces + adapters
  checks/                 # one module per check (A–E), pure functions where possible
  repair/                 # anchor frames, prompt templating, srt/vtt, ssml
  exports/                # json, pdf, markers
config/
  platform_rules/*.yaml   # with source_url + last_verified per rule
  generators/*.yaml       # prompt templates per generator, last_verified
  thresholds/default.yaml
eval/                     # eval harness + labelled set manifest (no videos committed)
fixtures/                 # clearly labelled test fixtures only
docs/
infra/                    # docker-compose, Dockerfiles, CI
```

The monorepo lives at the repository root (the `scripty/` prefix in the original sketch is the product, not an extra directory).

## 6. Data model (Postgres)

- workspace(id, name, plan, created_at) plus `training_opt_in`
- user(id, email, name) stored as `app_user`; membership(user_id, workspace_id, role)
- project(id, workspace_id, name, brand_kit_id?, created_at)
- brand_kit(id, workspace_id, palette jsonb, logo_asset_ids[], allowed_marks[], forbidden_terms[], disclaimers jsonb)
- asset(id, workspace_id, kind[video|image|script|brief|product_photo|logo], storage_key, sha256, meta jsonb)
- video(id, project_id, asset_id, duration_ms, fps, width, height, destination_platforms[], version_group_id?, status)
- scan(id, video_id, layers_enabled[], config_hash, status, started_at, finished_at, cost_estimate jsonb)
- shot(id, video_id, index, start_ms, end_ms, keyframe_keys[])
- transcript_word(id, video_id, start_ms, end_ms, text, confidence)
- ocr_span(id, video_id, start_ms, end_ms, bbox, text, confidence, track_id)
- entity_track(id, video_id, label, shots[], mask_keys jsonb, embedding_stats jsonb)
- flag(id, scan_id, check[A..E] stored as `check_code`, severity[critical|warning|info], confidence, start_ms, end_ms, shot_ids[], title, explanation, evidence jsonb, signal jsonb, threshold jsonb, model_versions jsonb, salience jsonb, status[open|intended|not_error|fixed])
- repair_kit(id, flag_id, anchor_frame_key?, prompts jsonb, files jsonb)
- feedback(id, flag_id, user_id, verdict[intended|not_error|confirmed], note, created_at)
- verdict(id, scan_id, decision[ship|fix_first|blocked], reasons jsonb)
- review_link(id, project_id, token_hash, expires_at, permissions)
- audit_event(id, workspace_id, actor_id, action, target, at, meta jsonb)

## 7. Pipeline (3-stage funnel: cheap checks first, VLM only where needed)

### Stage 1 — Ingest & slice

Probe with ffprobe; normalise to a working proxy (e.g. 720p, constant frame rate) while keeping the original for anchor frames.

Shot boundaries → shot rows; save boundary frames (last 3 frames of each shot, first 3 of the next).

Extract audio → WhisperX → transcript_word.

Sample frames (adaptive: denser near boundaries) for later stages.

### Stage 2 — Deterministic CV + text scoring (no LLM)

OCR pass on sampled frames → group into tracks by IoU over time → ocr_span.

Entity pass: propose main subjects (largest/most central, or user-tagged from a reference image) → SAM 2 masks tracked across the video → DINOv2 embeddings per mask per sampled frame.

Audio/text alignment: transcript vs captions (OCR tracks in the caption region, or an uploaded SRT) vs script vs brief.

Each check in §8 runs here and writes candidate flags with signals.

### Stage 3 — Targeted VLM diagnosis

Only for candidate flags above threshold. Send the flagged frames + the clean anchor frame + the structured signal (e.g. "DINOv2 cosine on mask 'jacket' dropped from 0.91 to 0.62 across cut S2→S3").

The VLM must return strict JSON: `{is_real_issue: bool, title, explanation, suggested_fix_notes}`. Validate with Pydantic; on invalid JSON, retry once, then mark "diagnosis unavailable" (never invent text).

If the VLM says `is_real_issue: false`, keep the flag at info severity with the VLM's reason, so it is still auditable.

Log the token/cost per scan in `scan.cost_estimate`.

Milestone 1 implements the stage list as separate jobs and records `not_implemented`. It does not run this funnel.

## 8. Checks (v1)

All thresholds live in `config/thresholds/default.yaml`, overridable per workspace. Defaults are placeholders until calibrated on the eval set; mark them `calibrated: false` until then.

### A. Entity & product lock

For each tracked entity, compare embeddings across shot boundaries (last frames of shot N vs first frames of N+1) and within a shot (rolling window).

Flag when similarity drops below threshold and stays low for ≥ k frames (ignore 1–2 frame blips).

Optional reference image: compare entity to the reference embedding as well.

Evidence: crops before/after, similarity series, mask previews.

### B. On-screen text stability

Within an OCR track, flag when the recognised string changes while the region stays put (edit distance above threshold, OCR confidence above floor).

If the user supplied expected text (brand name, product name, price), compare against it.

Evidence: crops per frame with recognised text.

### C. VO ↔ captions ↔ script ↔ claims

Caption timing: per caption line, offset between caption on-screen start and the first matching spoken word; flag above threshold (default 300 ms, configurable).

Caption text vs transcript: WER and phonetic match; flag spelling/brand-name errors.

Transcript vs script: missing lines, extra lines, misread words (alignment with word-level diff).

Claims: extract numbers, percentages, prices, dates, durations and offer words from transcript, on-screen text, script and brief. Normalise ("thirty percent" = "30%"). Flag any contradiction across sources. This check is high-severity by default.

Forbidden/regulated terms from the brand kit and from platform_rules → flag with the rule's source.

Use a small text LLM only to normalise and pair claims; the contradiction decision itself is deterministic and shown in evidence.

### D. Platform pre-flight

For each destination selected on upload, load `config/platform_rules/<platform>.yaml`.

Rules are data, e.g. allowed aspect ratios, max duration, caption safe-zone rectangles, "AI-generated content label required: true/false/unverified".

Output a checklist: pass / fail / not checkable / rule unverified. Never claim a rule is current unless `last_verified` is set.

### E. Lighting / colour jump at cuts

Compare boundary frames: mean colour temperature estimate, luminance histogram distance, dominant shadow direction is out of scope for v1.

Flag only when the jump is large and the shot pair shares an entity (same scene continuing). Skip at intentional scene changes (low entity overlap).

### Severity & salience

`salience = f(screen_time, area_fraction, centrality, on_main_subject)`; document the formula.

severity combines check type (claims and pre-flight fails start at critical), confidence and salience.

### Verdict

`blocked` if any open critical in checks C or D; `fix_first` if any open critical elsewhere or ≥ N open warnings; else `ship`. N configurable. Reasons list the flags that drove it.

## 9. Repair kits

- Anchor frame: last clean frame before the drift, from the original-resolution video, as PNG.
- Fix prompt: rendered from `config/generators/<generator>.yaml` templates using the entity description, the diagnosis and negative terms. Templates are editable by workspace admins. Mark templates `last_verified` and show "template unverified" in the UI when unset. Do not invent generator-specific syntax.
- Captions: corrected SRT and VTT with timestamps snapped to word timings.
- TTS fix: SSML snippet for the affected line (generic SSML; provider-specific variants via templates).
- Re-check a replaced shot: user uploads a replacement clip for shot N → splice into the proxy timeline → rerun checks only for shots N−1..N+1 → update flags (mark old ones fixed if resolved).

## 10. API (FastAPI, JSON, versioned under /v1)

- POST /uploads/sign → signed upload URL; POST /assets to register.
- POST /projects, GET /projects/:id
- POST /videos (asset_id, project_id, destinations, version_group_id?)
- POST /scans (video_id, layers, generator_target) → job id; GET /scans/:id (status, progress per stage)
- GET /scans/:id/flags, GET /flags/:id, POST /flags/:id/feedback
- GET /flags/:id/repair-kit
- POST /videos/:id/replace-shot (shot_index, asset_id)
- GET /scans/:id/export?format=json|pdf|frameio|premiere
- POST /review-links, GET /review/:token (read-only, client-viewer)
- GET /projects/:id/batch (all videos + latest verdicts)
- Webhooks (v1.1): scan.completed

Rate-limit per workspace; enforce free-tier scan quota server-side.

Milestone 1 implements auth, workspaces, projects, uploads, videos, scan create/get, and the inspection catalog. The remaining routes arrive with the milestones that produce their data.

## 11. Frontend

Screens (the review workspace itself is Milestone 2+; Milestone 1 covers sign-in, projects, new scan, honest progress, and settings):

- New scan: drop zone; optional reference image, script, brief, product photos; destination platforms; target generator; the inspection-layer list with presets (Product ad / Anime short / Narrative film) and per-layer toggles (only v1 checks are enabled; others show "coming later"); Run scan.
- Scan progress: per-stage progress from GET /scans/:id; no fake progress bars.
- Review workspace: video player with mask/box overlay for the selected flag; timeline lanes (shots with generator label, flags, VO waveform, captions); flag list; right-hand Repair Kit panel; "Intended" / "Not an error" / "Mark fixed"; the verdict card at the top.
- Pre-flight checklist tab per destination.
- Batch report: table of videos with score, criticals, warnings, verdict; export buttons.
- Client review link: read-only verdict, flags and evidence; comment box.
- Settings: brand kit, thresholds (admin), generator templates (admin), members, billing placeholder.

### Design system

- Background: a full-bleed landscape oil painting (misty mountains and lake) fixed behind the app. Asset path `apps/web/public/bg/landscape.jpg`. Confirm the image licence before shipping; keep it swappable via one CSS variable.
- Surfaces: frosted warm-cream panels: `background: rgba(250,248,243,0.80); backdrop-filter: blur(18px) saturate(1.1);` radius 22–28 px, soft shadow `0 12px 32px rgba(30,40,60,0.10)`.
- Colour tokens: ink `#1E2D3D`, text-muted `#435160`, text-subtle `#566472`, lake `#4A7BA6`, chip-bg `#E2EAF0`, chip-text `#2E4A63`, critical `#B4532A` / bg `#F3E2D8` / text `#8E3A1A`, warning `#C9962B` / bg `#F2EAD0` / text `#6B5112`, pass `#4F8A68` / bg `#E0ECE2` / text `#2F5E43`, lines `#D9E0E5`, code-bg `#F1F3F2`.
- Type: headings Cormorant Garamond 600 (large numbers too); body DM Sans 400/500/600; timecodes and code JetBrains Mono. Text must meet WCAG AA contrast on the frosted panels; on colour fills use white text only where contrast ≥ 4.5:1 (e.g. on critical), else ink.
- Pill buttons and chips; 44 px minimum touch targets; real `<button>`/`<a>`/`<label>`; keyboard navigation through flags (J/K next/previous flag, Space play/pause) once the review workspace exists.
- Responsive: the side panel stacks under the player below ~1024 px.

## 12. Evaluation harness (build early, it decides thresholds)

- `eval/manifest.csv`: video_uri, source, licence, labels_uri. Videos are real AI-generated or hybrid ads/clips the team has rights to use. Do not synthesise fake "ground truth".
- Labels format: per issue `{check, start_ms, end_ms, shot_ids, description}`, labelled by a human with a small labelling UI or a JSON editor.
- `eval/run.py`: runs the pipeline on the set and reports per-check precision, recall, and false positives per minute of video, plus cost and runtime per minute.
- Threshold sweep script producing a precision–recall curve per check; pick defaults to hit a target precision (start at ≥ 0.85) and write them to `config/thresholds/default.yaml` with `calibrated: true` and the eval run id.
- If the eval set is too small for a check (< 20 positives), report that clearly instead of a number.

Milestone 1 ships the manifest header and a README. It does not score anything.

## 13. Non-functional requirements

- A 30 s 1080p clip completes a v1 scan in under ~3 min on one mid-range GPU; report actual timings from the eval run rather than assuming.
- Cost per scan logged; VLM called only on flagged candidates.
- All uploads private; signed URLs expire; delete-on-request per workspace; videos not used for training without explicit workspace opt-in (store the flag).
- Structured logging with scan_id; Sentry (or similar) for errors.
- Unit tests for every check's pure logic; integration test running the pipeline on one fixture clip on CPU.

## 14. Milestones (build in this order)

**M1 — Skeleton (no ML yet).** Monorepo, docker-compose (Postgres, Redis, MinIO for local S3), FastAPI + Next.js running, auth, workspaces/projects, upload to storage, video + scan records, job queue with a no-op pipeline, CI. Done when: I can sign in, upload a video, start a scan, and see it move through stub stages honestly labelled "not implemented".

**M2 — Ingest + text checks (B, C, D).** Shot detection, audio + WhisperX, PaddleOCR tracks, checks B, C and D, flags with evidence, verdict, review workspace UI (player, timeline lanes, flag list, evidence), SRT/VTT/SSML repair files. Done when: on a real clip with a known caption lag and a known price contradiction, both are flagged with correct timestamps and evidence.

**M3 — Visual checks (A, E) + anchor frames + prompts.** SAM 2 + DINOv2 entity tracking, checks A and E, anchor frame extraction, generator templates from config, Repair Kit panel. Done when: on a real clip with a known wardrobe/product drift, the flag points at the right shot pair and the anchor frame is the last clean frame.

**M4 — VLM diagnosis + feedback + eval.** VLM adapters (two providers), strict-JSON diagnosis, Intended / Not an error feedback, eval harness + threshold sweep, calibrated defaults. Done when: the eval report runs end to end and thresholds in config are marked calibrated with an eval run id.

**M5 — Exports + batch + sharing + landing page.** JSON and PDF reports, Frame.io and Premiere marker exports, batch report page, client review link on review.getscripty.tech, re-check a replaced shot, free-tier quota, marketing landing page on getscripty.tech, `docs/DEPLOY.md` with DNS steps. Done when: an agency user can scan 5 versions, export a PDF, share a read-only link, replace one shot and see only that region re-checked.

**M6 — v1.1.** Version consistency across a version group, regional-language VO-vs-subtitle checks, product-truth OCR vs product photos, logo/trademark allowlist check.

## 15. Definition of done for v1

- No product code path shows invented flags, scores or metrics.
- Every flag has evidence, signal, threshold and model versions stored.
- Thresholds for A–E are calibrated on real labelled clips, with the eval report committed (`eval/reports/`).
- Platform rules and generator templates each show source and last-verified date, or an "unverified" badge.
- Production runs on getscripty.tech / app. / api. / review. hosts over HTTPS, with email sending from the domain verified.
- README covers local setup in under 15 minutes on CPU, how to switch to a GPU runtime, and how to run the eval.
