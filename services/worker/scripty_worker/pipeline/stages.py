"""Milestone 1 pipeline.

Each stage is idempotent on (video, stage, config hash). The only result it
records is that the stage is not implemented. It does not insert flags.
"""

from __future__ import annotations

import logging
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from scripty_api.clock import utcnow
from scripty_api.db.models import PipelineStageRun, Scan, Video
from scripty_api.db.session import session_scope
from scripty_api.pipeline_contract import NOT_IMPLEMENTED_MESSAGE, STAGE_IDS, next_stage
from scripty_api.queueing import enqueue_stage

logger = logging.getLogger("scripty.pipeline")


def run_all(scan_id: UUID) -> None:
    stage: str | None = "ingest"
    while stage is not None:
        stage = execute_stage(scan_id, stage)


def run_stage(scan_id: str, stage: str) -> None:
    nxt = execute_stage(UUID(scan_id), stage)
    if nxt is None:
        return
    error = enqueue_stage(UUID(scan_id), nxt)
    if error:
        fail_scan(UUID(scan_id), error)


def fail_scan(scan_id: UUID, message: str) -> None:
    with session_scope() as session:
        scan = session.get(Scan, scan_id)
        if scan is None or scan.status in {"finished", "failed"}:
            return
        scan.status = "failed"
        scan.error = message
        scan.finished_at = utcnow()
        video = session.get(Video, scan.video_id)
        if video is not None:
            video.status = "scan_failed"
        logger.error("scan failed", extra={"scan_id": str(scan_id), "status": "failed"})


def execute_stage(scan_id: UUID, stage: str) -> str | None:
    with session_scope() as session:
        scan = session.get(Scan, scan_id)
        if scan is None:
            logger.warning("scan missing", extra={"scan_id": str(scan_id)})
            return None
        if scan.status in {"finished", "failed"}:
            return None
        video = session.get(Video, scan.video_id)
        if video is None or stage not in STAGE_IDS:
            scan.status = "failed"
            scan.error = (
                "The video for this scan is missing."
                if video is None
                else "The pipeline was asked to run an unknown stage. Nothing was invented."
            )
            scan.finished_at = utcnow()
            if video is not None:
                video.status = "scan_failed"
            return None
        now = utcnow()
        if scan.started_at is None:
            scan.started_at = now
        scan.status = "running"
        video.status = "scan_running"
        existing = session.scalar(
            select(PipelineStageRun).where(
                PipelineStageRun.video_id == video.id,
                PipelineStageRun.stage == stage,
                PipelineStageRun.config_hash == scan.config_hash,
            )
        )
        if existing is None:
            row = PipelineStageRun(
                video_id=video.id,
                origin_scan_id=scan.id,
                stage=stage,
                config_hash=scan.config_hash,
                status="not_implemented",
                message=NOT_IMPLEMENTED_MESSAGE,
                model_versions={"implementation": "none", "models": []},
                started_at=now,
                finished_at=now,
            )
            try:
                with session.begin_nested():
                    session.add(row)
                    session.flush()
            except IntegrityError:
                existing = session.scalar(
                    select(PipelineStageRun).where(
                        PipelineStageRun.video_id == video.id,
                        PipelineStageRun.stage == stage,
                        PipelineStageRun.config_hash == scan.config_hash,
                    )
                )
                if existing is None:
                    raise
        nxt = next_stage(stage)
        logger.info(
            "stage result",
            extra={"scan_id": str(scan.id), "stage": stage, "status": "not_implemented"},
        )
        if nxt is None:
            scan.status = "finished"
            scan.finished_at = utcnow()
            scan.cost_estimate = None
            video.status = "scan_finished"
        return nxt
