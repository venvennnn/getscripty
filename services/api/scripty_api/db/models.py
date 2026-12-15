"""Postgres tables for Scripty.

Milestone 1 writes users, workspaces, projects, assets, videos, scans,
pipeline stage rows, and audit events. The check tables exist so later
milestones do not reshape the schema, and nothing in this milestone inserts
flags, verdicts, or repair kits.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from scripty_api.db.base import Base

UUID = PGUUID(as_uuid=True)


class IdMixin:
    id: Mapped[uuid.UUID] = mapped_column(UUID, primary_key=True, default=uuid.uuid4)


class CreatedMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


def _json_object() -> dict[str, object]:
    return {}


def _uuid_list() -> list[uuid.UUID]:
    return []


def _str_list() -> list[str]:
    return []


class Workspace(IdMixin, CreatedMixin, Base):
    __tablename__ = "workspace"

    name: Mapped[str] = mapped_column(String(120), nullable=False)
    plan: Mapped[str] = mapped_column(String(32), nullable=False, server_default=text("'free'"))
    training_opt_in: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )


class User(IdMixin, CreatedMixin, Base):
    __tablename__ = "app_user"

    email: Mapped[str] = mapped_column(String(320), nullable=False, unique=True)
    name: Mapped[str | None] = mapped_column(String(120))


class Membership(Base):
    __tablename__ = "membership"
    __table_args__ = (
        CheckConstraint(
            "role IN ('owner', 'editor', 'reviewer', 'client-viewer')",
            name="ck_membership_role",
        ),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("app_user.id", ondelete="CASCADE"), primary_key=True
    )
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspace.id", ondelete="CASCADE"), primary_key=True
    )
    role: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class UserSession(IdMixin, CreatedMixin, Base):
    __tablename__ = "user_session"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("app_user.id", ondelete="CASCADE"), nullable=False, index=True
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class MagicLink(IdMixin, CreatedMixin, Base):
    __tablename__ = "magic_link"

    email: Mapped[str] = mapped_column(String(320), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class BrandKit(IdMixin, CreatedMixin, Base):
    __tablename__ = "brand_kit"

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspace.id", ondelete="CASCADE"), nullable=False, index=True
    )
    palette: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False, default=_json_object)
    logo_asset_ids: Mapped[list[uuid.UUID]] = mapped_column(
        ARRAY(PGUUID(as_uuid=True)), nullable=False, default=_uuid_list
    )
    allowed_marks: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False, default=_str_list)
    forbidden_terms: Mapped[list[str]] = mapped_column(
        ARRAY(Text), nullable=False, default=_str_list
    )
    disclaimers: Mapped[dict[str, object]] = mapped_column(
        JSONB, nullable=False, default=_json_object
    )


class Project(IdMixin, CreatedMixin, Base):
    __tablename__ = "project"

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspace.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    brand_kit_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("brand_kit.id"))


class Asset(IdMixin, CreatedMixin, Base):
    __tablename__ = "asset"
    __table_args__ = (
        CheckConstraint(
            "kind IN ('video', 'image', 'script', 'brief', 'product_photo', 'logo')",
            name="ck_asset_kind",
        ),
    )

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspace.id", ondelete="CASCADE"), nullable=False, index=True
    )
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(500), nullable=False, unique=True)
    sha256: Mapped[str | None] = mapped_column(String(64))
    sha256_verified: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    meta: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False, default=_json_object)


class UploadIntent(IdMixin, CreatedMixin, Base):
    __tablename__ = "upload_intent"

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspace.id", ondelete="CASCADE"), nullable=False, index=True
    )
    storage_key: Mapped[str] = mapped_column(String(500), nullable=False, unique=True)
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    content_type: Mapped[str] = mapped_column(String(200), nullable=False)
    filename: Mapped[str] = mapped_column(String(200), nullable=False)
    byte_size: Mapped[int] = mapped_column(BigInteger, nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Video(IdMixin, CreatedMixin, Base):
    __tablename__ = "video"
    __table_args__ = (
        CheckConstraint(
            "status IN ('uploaded', 'scan_queued', 'scan_running', 'scan_finished', 'scan_failed')",
            name="ck_video_status",
        ),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("project.id", ondelete="CASCADE"), nullable=False, index=True
    )
    asset_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("asset.id", ondelete="RESTRICT"), nullable=False
    )
    duration_ms: Mapped[int | None] = mapped_column(Integer)
    fps: Mapped[float | None] = mapped_column(Float)
    width: Mapped[int | None] = mapped_column(Integer)
    height: Mapped[int | None] = mapped_column(Integer)
    destination_platforms: Mapped[list[str]] = mapped_column(
        ARRAY(Text), nullable=False, default=_str_list
    )
    version_group_id: Mapped[uuid.UUID | None] = mapped_column(PGUUID(as_uuid=True))
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'uploaded'")
    )


class Scan(IdMixin, CreatedMixin, Base):
    __tablename__ = "scan"
    __table_args__ = (
        CheckConstraint(
            "status IN ('queued', 'running', 'finished', 'failed')",
            name="ck_scan_status",
        ),
    )

    video_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("video.id", ondelete="CASCADE"), nullable=False, index=True
    )
    layers_enabled: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False)
    generator_target: Mapped[str | None] = mapped_column(String(64))
    inputs: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False, default=_json_object)
    config_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, server_default=text("'queued'"))
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cost_estimate: Mapped[dict[str, object] | None] = mapped_column(JSONB)
    error: Mapped[str | None] = mapped_column(Text)


class PipelineStageRun(IdMixin, Base):
    __tablename__ = "pipeline_stage_run"
    __table_args__ = (
        UniqueConstraint("video_id", "stage", "config_hash", name="uq_stage_run"),
        CheckConstraint(
            "status IN ('queued', 'running', 'not_implemented', 'failed', 'not_run')",
            name="ck_stage_status",
        ),
    )

    video_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("video.id", ondelete="CASCADE"), nullable=False
    )
    origin_scan_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("scan.id", ondelete="CASCADE"), nullable=False
    )
    stage: Mapped[str] = mapped_column(String(32), nullable=False)
    config_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    model_versions: Mapped[dict[str, object]] = mapped_column(
        JSONB, nullable=False, default=_json_object
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Shot(IdMixin, Base):
    __tablename__ = "shot"

    video_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("video.id", ondelete="CASCADE"), nullable=False, index=True
    )
    index: Mapped[int] = mapped_column(Integer, nullable=False)
    start_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    end_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    keyframe_keys: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False, default=_str_list)


class TranscriptWord(IdMixin, Base):
    __tablename__ = "transcript_word"

    video_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("video.id", ondelete="CASCADE"), nullable=False, index=True
    )
    start_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    end_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)


class OcrSpan(IdMixin, Base):
    __tablename__ = "ocr_span"

    video_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("video.id", ondelete="CASCADE"), nullable=False, index=True
    )
    start_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    end_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    bbox: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    track_id: Mapped[str] = mapped_column(String(64), nullable=False)


class EntityTrack(IdMixin, Base):
    __tablename__ = "entity_track"

    video_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("video.id", ondelete="CASCADE"), nullable=False, index=True
    )
    label: Mapped[str] = mapped_column(String(200), nullable=False)
    shots: Mapped[list[uuid.UUID]] = mapped_column(
        ARRAY(PGUUID(as_uuid=True)), nullable=False, default=_uuid_list
    )
    mask_keys: Mapped[dict[str, object]] = mapped_column(
        JSONB, nullable=False, default=_json_object
    )
    embedding_stats: Mapped[dict[str, object]] = mapped_column(
        JSONB, nullable=False, default=_json_object
    )


class Flag(IdMixin, Base):
    __tablename__ = "flag"
    __table_args__ = (
        CheckConstraint("check_code IN ('A', 'B', 'C', 'D', 'E')", name="ck_flag_check"),
        CheckConstraint(
            "severity IN ('critical', 'warning', 'info')",
            name="ck_flag_severity",
        ),
        CheckConstraint(
            "status IN ('open', 'intended', 'not_error', 'fixed')",
            name="ck_flag_status",
        ),
    )

    scan_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("scan.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Stored as check_code because CHECK is reserved in Postgres. The API calls it check.
    check_code: Mapped[str] = mapped_column(String(1), nullable=False)
    severity: Mapped[str] = mapped_column(String(16), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    start_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    end_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    shot_ids: Mapped[list[uuid.UUID]] = mapped_column(
        ARRAY(PGUUID(as_uuid=True)), nullable=False, default=_uuid_list
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    evidence: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    signal: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    threshold: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    model_versions: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    salience: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)


class RepairKit(IdMixin, Base):
    __tablename__ = "repair_kit"

    flag_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("flag.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    anchor_frame_key: Mapped[str | None] = mapped_column(String(500))
    prompts: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False, default=_json_object)
    files: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False, default=_json_object)


class Feedback(IdMixin, CreatedMixin, Base):
    __tablename__ = "feedback"
    __table_args__ = (
        CheckConstraint(
            "verdict IN ('intended', 'not_error', 'confirmed')",
            name="ck_feedback_verdict",
        ),
    )

    flag_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("flag.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("app_user.id"), nullable=False)
    verdict: Mapped[str] = mapped_column(String(32), nullable=False)
    note: Mapped[str | None] = mapped_column(Text)


class Verdict(IdMixin, Base):
    __tablename__ = "verdict"
    __table_args__ = (
        CheckConstraint(
            "decision IN ('ship', 'fix_first', 'blocked')",
            name="ck_verdict_decision",
        ),
    )

    scan_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("scan.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    decision: Mapped[str] = mapped_column(String(16), nullable=False)
    reasons: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)


class ReviewLink(IdMixin, CreatedMixin, Base):
    __tablename__ = "review_link"

    project_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("project.id", ondelete="CASCADE"), nullable=False, index=True
    )
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    permissions: Mapped[dict[str, object]] = mapped_column(
        JSONB, nullable=False, default=_json_object
    )


class AuditEvent(IdMixin, Base):
    __tablename__ = "audit_event"

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspace.id", ondelete="CASCADE"), nullable=False, index=True
    )
    actor_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("app_user.id"))
    action: Mapped[str] = mapped_column(String(80), nullable=False)
    target: Mapped[str] = mapped_column(String(200), nullable=False)
    at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    meta: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False, default=_json_object)
