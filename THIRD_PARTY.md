# Third-party notices

Versions below are the ones resolved for Milestone 1. Confirm a licence again before upgrading a package or adding a model weight.

Machine-learning libraries named in the product spec (PySceneDetect, WhisperX, PaddleOCR, SAM 2, DINOv2, InsightFace, OpenCV, PyAV) are **not** dependencies yet. InsightFace weights may be non-commercial; they are not vendored.

## Python

| Package | Version | Licence |
| --- | --- | --- |
| FastAPI | 0.168.1 | MIT |
| Starlette | 1.10.0 | BSD-3-Clause |
| Uvicorn | 0.57.0 | BSD-3-Clause |
| Pydantic | 2.14.4 | MIT |
| pydantic-settings | 2.16.4 | MIT |
| SQLAlchemy | 2.1.10 | MIT |
| Alembic | 1.20.1 | MIT |
| psycopg | 3.3.10 | LGPL-3.0-only |
| Redis (redis-py) | 8.2.1 | MIT |
| RQ | 3.1.0 | BSD-2-Clause |
| PyJWT | 2.15.1 | MIT |
| boto3 | 1.45.0 | Apache-2.0 |
| httpx | 0.29.0 | BSD-3-Clause |
| PyYAML | 6.0.5 | MIT |
| email-validator | 2.4.0 | Unlicense |
| sentry-sdk | 3.1.0 | MIT |

psycopg is used unmodified as a library. The app does not ship a modified copy.

## JavaScript

| Package | Version | Licence |
| --- | --- | --- |
| Next.js | 15.5.29 | MIT |
| React | 19.3.1 | MIT |
| react-dom | 19.3.1 | MIT |
| Tailwind CSS | 3.4.19 | MIT |

## Fonts

Cormorant Garamond, DM Sans, and JetBrains Mono are loaded with `next/font` from Google Fonts. All three are under the SIL Open Font License 1.1. The app does not commit the font files.

## Images

`apps/web/public/bg/landscape.jpg` is an original picture made for this product (misty mountains and a lake). It is first-party art, swappable by changing the `--bg-image` variable in `apps/web/app/globals.css`. It is not a reproduction of a known painting.

`apps/web/public/brand/mark.svg`, `wordmark.svg`, and `apps/web/app/icon.svg` are original marks for Scripty.

## Infrastructure images

`infra/docker-compose.yml` pulls `postgres:16`, `redis:7`, `minio/minio`, and `minio/mc`. Those images are not redistributed in this repository. Their upstream licences apply when you run Compose.
