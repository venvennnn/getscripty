# Scripty

Continuity QA for AI video. Scripty inspects an exported cut — AI-generated or hybrid — and, once the checks exist, reports continuity, text, claim, and platform issues with evidence.

This repository is at **Milestone 1**: you can sign in, upload a video, start a scan, and watch the pipeline move through stages that say **not implemented**. Those stages do not analyse the file. They write no flags, scores, or verdict.

The product name is Scripty. On a film set, “scripty” is the nickname for the script supervisor.

## What runs today

- Next.js app (`@scripty/web`) with sign-in, projects, upload, scan progress, and settings.
- FastAPI (`scripty_api`) under `/v1`: magic-link auth, workspaces, projects, signed uploads, video and scan records.
- RQ worker (`scripty_worker`) on the queue `scripty`. Each stage is its own job, keyed by `(video_id, stage, config_hash)`. A second scan with the same inputs reuses the stage row.
- Postgres, Redis, and S3-compatible storage (MinIO in Compose, or the local filesystem).

## What is stubbed

Every pipeline stage (`ingest`, `shots`, `audio`, `ocr`, `entities`, `checks`, `synth`) stores status `not_implemented` and this message:

> Not implemented. This stage did not analyse the video, so it produced no findings.

Model wrappers raise if something calls them. `RUNTIME=gpu` refuses to start and names `workers/runtime.py`’s successor, `scripty_worker/runtime.py`. Duration, frame size, verdict, and cost stay empty and the UI says **not available yet**. Platform rules and generator templates ship with `source_url` and `last_verified` unset, and the UI badges them **unverified**. Thresholds in `config/thresholds/default.yaml` are `calibrated: false` and are not applied.

## Why RQ

Celery and RQ both fit the stack. RQ is the queue because each stage is one function, Redis is already required, and a job id of `{scan_id}-{stage}` makes a repeat enqueue a no-op. Tests set `QUEUE_BACKEND=inline`, which runs the same stage functions in the API process and still writes the same rows.

## Local setup

Python 3.11, Node 22, pnpm 10, and ffmpeg. Two ways to get Postgres, Redis, and storage:

**Docker Compose** (Postgres 16, Redis 7, MinIO, API, worker, web):

```bash
cp .env.example .env
cp apps/web/.env.example apps/web/.env.local
docker compose -f infra/docker-compose.yml up --build
```

Compose uses the dev passwords in that file. Open http://localhost:3000. The API is on port 8000 inside the stack; the browser talks to the Next.js app, which proxies `/v1`.

**Without Docker** (this is enough to exercise Milestone 1):

```bash
# Postgres database `scripty`, user `scripty`, password `scripty`
# Redis on localhost:6379
cp .env.example .env
```

In `.env`, set `STORAGE_BACKEND=filesystem` when MinIO is not running. Leave `EMAIL_BACKEND=console` and `ENVIRONMENT=development` so the sign-in page can show the magic link. That link is omitted unless both of those are set.

```bash
uv sync --all-packages
uv run alembic -c services/api/alembic.ini upgrade head
pnpm install
cp apps/web/.env.example apps/web/.env.local
```

Three processes:

```bash
uv run uvicorn scripty_api.main:app --host 127.0.0.1 --port 8000
uv run python -m scripty_worker
pnpm --filter @scripty/web dev
```

Sign in with any email, open the development link, create a project, upload a video, and run a scan. With the worker running you will see stages leave `Queued` and finish as `Not implemented`. There is no artificial delay and no percentage bar.

`GET /health` reports `ok` when Postgres, Redis, and storage all answer, `degraded` when the database is up and another dependency is not, and `503` when the database is down.

## GPU runtime

`RUNTIME=cpu` is the only runtime that starts. It reports models as not loaded. `RUNTIME=gpu` exits before the worker takes a job. A later milestone will point that setting at a rented GPU without changing the stage functions.

## Checks and config

`config/platform_rules/*.yaml` and `config/generators/*.yaml` are placeholders. Do not treat a null `last_verified` as a current rule. `config/layers.yaml` lists checks A–E as not implemented, plus the items the spec leaves for later.

## Schema notes

The user table is `app_user` because `USER` is reserved in Postgres. The flag column is `check_code` because `CHECK` is reserved. The API still calls that field `check`.

## Tests

```bash
uv run ruff check && uv run ruff format --check && uv run mypy && uv run pytest
pnpm lint && pnpm typecheck && pnpm --filter @scripty/web exec prettier --check .
```

Pytest uses the `scripty_test` database, Redis, `QUEUE_BACKEND=inline`, `STORAGE_BACKEND=filesystem`, and `EMAIL_BACKEND=outbox`. The outbox mailer never returns a magic link in JSON.

## Hosts

Production hosts come from environment variables: `NEXT_PUBLIC_SITE_URL`, `NEXT_PUBLIC_APP_URL`, `NEXT_PUBLIC_API_URL`, `REVIEW_BASE_URL`, and `EMAIL_FROM`. Local defaults are in `.env.example`. CORS allows the app and review origins, plus localhost when `ENVIRONMENT=development`. The session cookie name is `scripty_session`. Set `COOKIE_DOMAIN=.getscripty.tech` only in production.

DNS for the public hosts is a later milestone (`docs/DEPLOY.md`).

## Packages

| Piece | Name |
| --- | --- |
| Python API | `scripty_api` |
| Python worker | `scripty_worker` |
| npm app | `@scripty/web` |
| API image | `scripty-api` |
| Worker image | `scripty-worker` |

## Next

Milestone 2: shot boundaries, audio and WhisperX, PaddleOCR tracks, checks B, C, and D, flags that carry evidence, a verdict, and the review workspace. Do not start it until Milestone 1’s acceptance path stays green.
