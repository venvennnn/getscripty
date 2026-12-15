"""Build scan responses from stored rows. Missing analysis stays null."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from scripty_api.catalog import Catalog
from scripty_api.db.models import Asset, Flag, PipelineStageRun, Scan, Verdict, Video
from scripty_api.pipeline_contract import STAGES, stage_label


class StageOut(BaseModel):
    id: str
    label: str
    status: str
    message: str
    reused: bool
    model_versions: dict[str, Any]
    started_at: datetime | None
    finished_at: datetime | None


class FlagOut(BaseModel):
    id: UUID
    check: str
    severity: str
    confidence: float
    start_ms: int
    end_ms: int
    shot_ids: list[UUID]
    title: str
    explanation: str
    evidence: dict[str, Any]
    signal: dict[str, Any]
    threshold: dict[str, Any]
    model_versions: dict[str, Any]
    salience: dict[str, Any]
    status: str


class VideoBrief(BaseModel):
    id: UUID
    filename: str | None
    status: str
    duration_ms: int | None
    fps: float | None
    width: int | None
    height: int | None


class DestinationOut(BaseModel):
    id: str
    label: str
    unverified: bool


class GeneratorOut(BaseModel):
    id: str
    label: str
    template_unverified: bool


class VerdictOut(BaseModel):
    decision: str
    reasons: dict[str, Any]


class ScanOut(BaseModel):
    id: UUID
    video_id: UUID
    project_id: UUID
    status: str
    error: str | None
    summary: str
    layers_enabled: list[str]
    generator: GeneratorOut | None
    config_hash: str
    destinations: list[DestinationOut]
    inputs: dict[str, Any]
    started_at: datetime | None
    finished_at: datetime | None
    created_at: datetime
    cost_estimate: dict[str, Any] | None
    verdict: VerdictOut | None
    video: VideoBrief
    stages: list[StageOut]
    flags: list[FlagOut]
    flags_note: str | None
    preflight_note: str | None


def build_scan(db: Session, scan: Scan, catalog: Catalog) -> ScanOut:
    video = db.get(Video, scan.video_id)
    if video is None:
        raise RuntimeError("Scan is missing its video.")
    asset = db.get(Asset, video.asset_id)
    filename = None
    if asset is not None and isinstance(asset.meta, dict):
        raw_name = asset.meta.get("filename")
        if isinstance(raw_name, str):
            filename = raw_name
    rows = db.scalars(
        select(PipelineStageRun).where(
            PipelineStageRun.video_id == video.id,
            PipelineStageRun.config_hash == scan.config_hash,
        )
    ).all()
    by_stage = {row.stage: row for row in rows}
    stages: list[StageOut] = []
    for spec in STAGES:
        row = by_stage.get(spec.id)
        if row is None:
            if scan.status == "failed":
                status = "not_run"
                message = "This stage did not run."
            elif scan.status == "finished":
                status = "not_run"
                message = "This stage has no record."
            else:
                status = "queued"
                message = "Waiting for the worker."
            stages.append(
                StageOut(
                    id=spec.id,
                    label=spec.label,
                    status=status,
                    message=message,
                    reused=False,
                    model_versions={"implementation": "none", "models": []},
                    started_at=None,
                    finished_at=None,
                )
            )
            continue
        stages.append(
            StageOut(
                id=row.stage,
                label=stage_label(row.stage),
                status=row.status,
                message=row.message,
                reused=row.origin_scan_id != scan.id,
                model_versions=_model_versions(row.model_versions),
                started_at=row.started_at,
                finished_at=row.finished_at,
            )
        )
    flag_rows = db.scalars(
        select(Flag).where(Flag.scan_id == scan.id).order_by(Flag.start_ms)
    ).all()
    flags = [
        FlagOut(
            id=flag.id,
            check=flag.check_code,
            severity=flag.severity,
            confidence=flag.confidence,
            start_ms=flag.start_ms,
            end_ms=flag.end_ms,
            shot_ids=list(flag.shot_ids),
            title=flag.title,
            explanation=flag.explanation,
            evidence=_object_dict(flag.evidence),
            signal=_object_dict(flag.signal),
            threshold=_object_dict(flag.threshold),
            model_versions=_object_dict(flag.model_versions),
            salience=_object_dict(flag.salience),
            status=flag.status,
        )
        for flag in flag_rows
    ]
    verdict_row = db.scalar(select(Verdict).where(Verdict.scan_id == scan.id))
    verdict = None
    if verdict_row is not None:
        verdict = VerdictOut(
            decision=verdict_row.decision,
            reasons=_object_dict(verdict_row.reasons),
        )
    generator = None
    if scan.generator_target:
        doc = catalog.generator(scan.generator_target)
        generator = GeneratorOut(
            id=scan.generator_target,
            label=doc.label if doc else scan.generator_target,
            template_unverified=True if doc is None else doc.unverified,
        )
    destinations = []
    for destination_id in video.destination_platforms:
        platform = catalog.platform(destination_id)
        destinations.append(
            DestinationOut(
                id=destination_id,
                label=platform.label if platform else destination_id,
                unverified=True if platform is None else platform.unverified,
            )
        )
    checks_ran = any(stage.id == "checks" and stage.status == "not_implemented" for stage in stages)
    all_unimplemented = bool(stages) and all(stage.status == "not_implemented" for stage in stages)
    if not flags and all_unimplemented:
        flags_note: str | None = "No flags. None of the checks ran."
    elif not flags:
        flags_note = "No flags recorded for this scan."
    else:
        flags_note = None
    preflight_note = "Platform pre-flight did not run." if checks_ran else None
    return ScanOut(
        id=scan.id,
        video_id=scan.video_id,
        project_id=video.project_id,
        status=scan.status,
        error=scan.error,
        summary=_summary(scan, stages),
        layers_enabled=list(scan.layers_enabled),
        generator=generator,
        config_hash=scan.config_hash,
        destinations=destinations,
        inputs=_object_dict(scan.inputs),
        started_at=scan.started_at,
        finished_at=scan.finished_at,
        created_at=scan.created_at,
        cost_estimate=_optional_dict(scan.cost_estimate),
        verdict=verdict,
        video=VideoBrief(
            id=video.id,
            filename=filename,
            status=video.status,
            duration_ms=video.duration_ms,
            fps=video.fps,
            width=video.width,
            height=video.height,
        ),
        stages=stages,
        flags=flags,
        flags_note=flags_note,
        preflight_note=preflight_note,
    )


def _summary(scan: Scan, stages: list[StageOut]) -> str:
    if scan.status == "queued":
        if scan.error:
            return scan.error
        return "Queued. Waiting for the worker. No analysis has run."
    if scan.status == "running":
        return "Running. Stages without a result have not analysed the video."
    if scan.status == "failed":
        return scan.error or "The scan failed. No findings were added to fill the gap."
    if stages and all(stage.status == "not_implemented" for stage in stages):
        return (
            "Finished. Every stage reported not implemented. "
            "No flags, scores, or verdict were produced."
        )
    return "Finished."


def _model_versions(value: object) -> dict[str, Any]:
    raw = value if isinstance(value, dict) else {}
    implementation = raw.get("implementation")
    models = raw.get("models")
    names = [item for item in models if isinstance(item, str)] if isinstance(models, list) else []
    return {
        "implementation": implementation if isinstance(implementation, str) else "unknown",
        "models": names,
    }


def _object_dict(value: object) -> dict[str, Any]:
    if isinstance(value, dict):
        return dict(value)
    return {}


def _optional_dict(value: object) -> dict[str, Any] | None:
    if value is None:
        return None
    if isinstance(value, dict):
        return dict(value)
    return None
