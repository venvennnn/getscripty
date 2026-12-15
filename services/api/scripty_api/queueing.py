"""Enqueue pipeline stages. Inline mode runs them in-process for tests."""

from __future__ import annotations

import logging
from uuid import UUID

from redis import Redis
from rq import Queue
from rq.exceptions import InvalidJobOperation

from scripty_api.settings import get_settings

logger = logging.getLogger("scripty.queue")


def enqueue_stage(scan_id: UUID, stage: str) -> str | None:
    settings = get_settings()
    try:
        connection = Redis.from_url(
            settings.redis_url,
            socket_connect_timeout=2,
            socket_timeout=2,
        )
        queue = Queue("scripty", connection=connection)
        queue.enqueue(
            "scripty_worker.pipeline.stages.run_stage",
            str(scan_id),
            stage,
            job_id=f"{scan_id}-{stage}",
            result_ttl=0,
            failure_ttl=24 * 60 * 60,
        )
        return None
    except InvalidJobOperation:
        return None
    except Exception as exc:
        logger.error(
            "enqueue failed",
            extra={
                "scan_id": str(scan_id),
                "stage": stage,
                "error_type": type(exc).__name__,
            },
        )
        return "Could not reach the job queue. The scan was saved and has not started."


def dispatch_scan(scan_id: UUID) -> str | None:
    settings = get_settings()
    if settings.queue_backend == "inline":
        from scripty_worker.pipeline.stages import run_all

        run_all(scan_id)
        return None
    if settings.queue_backend == "rq":
        return enqueue_stage(scan_id, "ingest")
    return f"Queue backend {settings.queue_backend} is not supported."
