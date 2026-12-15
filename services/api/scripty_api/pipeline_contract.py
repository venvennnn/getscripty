"""Stage names shared by the API and the worker.

Milestone 1 runs every stage and records that it is not implemented.
The list is the contract for progress, not a claim that analysis happened.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class StageSpec:
    id: str
    label: str


STAGES: tuple[StageSpec, ...] = (
    StageSpec("ingest", "Ingest and proxy"),
    StageSpec("shots", "Shot boundaries"),
    StageSpec("audio", "Audio and transcript"),
    StageSpec("ocr", "On-screen text"),
    StageSpec("entities", "Entity tracking"),
    StageSpec("checks", "Continuity checks"),
    StageSpec("synth", "Repair kits"),
)

STAGE_IDS: tuple[str, ...] = tuple(stage.id for stage in STAGES)

NOT_IMPLEMENTED_MESSAGE = (
    "Not implemented. This stage did not analyse the video, so it produced no findings."
)

PIPELINE_VERSION = "m1-stub-v1"


def stage_label(stage_id: str) -> str:
    for stage in STAGES:
        if stage.id == stage_id:
            return stage.label
    return stage_id


def next_stage(stage_id: str) -> str | None:
    index = STAGE_IDS.index(stage_id)
    if index + 1 == len(STAGE_IDS):
        return None
    return STAGE_IDS[index + 1]
