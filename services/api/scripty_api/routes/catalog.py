from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel

from scripty_api.deps import AppCatalog, Current

router = APIRouter(prefix="/config", tags=["config"])


class RuleOut(BaseModel):
    id: str
    title: str
    value: Any
    source_url: str | None
    last_verified: str | None
    note: str | None
    unverified: bool
    checkable: bool


class PlatformOut(BaseModel):
    id: str
    label: str
    source_url: str | None
    last_verified: str | None
    unverified: bool
    rules: list[RuleOut]


class TemplateOut(BaseModel):
    id: str
    title: str
    body: str | None
    source_url: str | None
    last_verified: str | None
    note: str | None
    unverified: bool


class GeneratorOut(BaseModel):
    id: str
    label: str
    template_unverified: bool
    templates: list[TemplateOut]


class LayerOut(BaseModel):
    id: str
    title: str
    implemented: bool


class ComingLaterOut(BaseModel):
    id: str
    title: str


class PresetOut(BaseModel):
    id: str
    label: str
    description: str
    layers: list[str]


class InspectionOut(BaseModel):
    layers: list[LayerOut]
    coming_later: list[ComingLaterOut]
    presets: list[PresetOut]


class ThresholdOut(BaseModel):
    calibrated: bool
    eval_run_id: str | None
    document: dict[str, Any]


@router.get("/platforms")
def platforms(principal: Current, catalog: AppCatalog) -> list[PlatformOut]:
    del principal
    return [
        PlatformOut(
            id=item.id,
            label=item.label,
            source_url=item.source_url,
            last_verified=item.last_verified,
            unverified=item.unverified,
            rules=[
                RuleOut(
                    id=rule.id,
                    title=rule.title,
                    value=rule.value,
                    source_url=rule.source_url,
                    last_verified=rule.last_verified,
                    note=rule.note,
                    unverified=rule.unverified,
                    checkable=rule.checkable,
                )
                for rule in item.rules
            ],
        )
        for item in catalog.platforms
    ]


@router.get("/generators")
def generators(principal: Current, catalog: AppCatalog) -> list[GeneratorOut]:
    del principal
    return [
        GeneratorOut(
            id=item.id,
            label=item.label,
            template_unverified=item.unverified,
            templates=[
                TemplateOut(
                    id=template.id,
                    title=template.title,
                    body=template.body,
                    source_url=template.source_url,
                    last_verified=template.last_verified,
                    note=template.note,
                    unverified=template.unverified,
                )
                for template in item.templates
            ],
        )
        for item in catalog.generators
    ]


@router.get("/inspection")
def inspection(principal: Current, catalog: AppCatalog) -> InspectionOut:
    del principal
    return InspectionOut(
        layers=[
            LayerOut(id=layer.id, title=layer.title, implemented=layer.implemented)
            for layer in catalog.layers
        ],
        coming_later=[
            ComingLaterOut(id=item.id, title=item.title) for item in catalog.coming_later
        ],
        presets=[
            PresetOut(
                id=preset.id,
                label=preset.label,
                description=preset.description,
                layers=list(preset.layers),
            )
            for preset in catalog.presets
        ],
    )


@router.get("/thresholds")
def thresholds(principal: Current, catalog: AppCatalog) -> ThresholdOut:
    del principal
    eval_run_id = catalog.thresholds.get("eval_run_id")
    return ThresholdOut(
        calibrated=catalog.thresholds_calibrated,
        eval_run_id=eval_run_id if isinstance(eval_run_id, str) else None,
        document=catalog.thresholds,
    )
