"""Load versioned platform rules, generator templates, and thresholds.

Rules without last_verified are unverified. This loader does not fill in
missing values.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

import yaml


class CatalogError(Exception):
    pass


@dataclass(frozen=True)
class RuleDoc:
    id: str
    title: str
    value: object
    source_url: str | None
    last_verified: str | None
    note: str | None

    @property
    def unverified(self) -> bool:
        return self.last_verified is None

    @property
    def checkable(self) -> bool:
        return self.value is not None and self.last_verified is not None


@dataclass(frozen=True)
class PlatformDoc:
    id: str
    label: str
    source_url: str | None
    last_verified: str | None
    rules: tuple[RuleDoc, ...]

    @property
    def unverified(self) -> bool:
        return self.last_verified is None or any(rule.unverified for rule in self.rules)


@dataclass(frozen=True)
class TemplateDoc:
    id: str
    title: str
    body: str | None
    source_url: str | None
    last_verified: str | None
    note: str | None

    @property
    def unverified(self) -> bool:
        return self.last_verified is None


@dataclass(frozen=True)
class GeneratorDoc:
    id: str
    label: str
    templates: tuple[TemplateDoc, ...]

    @property
    def unverified(self) -> bool:
        return any(template.unverified for template in self.templates) or not self.templates


@dataclass(frozen=True)
class LayerDoc:
    id: str
    title: str
    implemented: bool


@dataclass(frozen=True)
class ComingLaterDoc:
    id: str
    title: str


@dataclass(frozen=True)
class PresetDoc:
    id: str
    label: str
    description: str
    layers: tuple[str, ...]


@dataclass(frozen=True)
class Catalog:
    platforms: tuple[PlatformDoc, ...]
    generators: tuple[GeneratorDoc, ...]
    layers: tuple[LayerDoc, ...]
    coming_later: tuple[ComingLaterDoc, ...]
    presets: tuple[PresetDoc, ...]
    thresholds: dict[str, object]
    thresholds_bytes: bytes

    def platform(self, platform_id: str) -> PlatformDoc | None:
        for item in self.platforms:
            if item.id == platform_id:
                return item
        return None

    def generator(self, generator_id: str) -> GeneratorDoc | None:
        for item in self.generators:
            if item.id == generator_id:
                return item
        return None

    @property
    def thresholds_calibrated(self) -> bool:
        return self.thresholds.get("calibrated") is True


def load_catalog(config_dir: Path) -> Catalog:
    platforms = _load_platforms(config_dir / "platform_rules")
    generators = _load_generators(config_dir / "generators")
    layers, coming_later = _load_layers(config_dir / "layers.yaml")
    presets = _load_presets(config_dir / "presets.yaml", {layer.id for layer in layers})
    thresholds_path = config_dir / "thresholds" / "default.yaml"
    thresholds_bytes = thresholds_path.read_bytes()
    thresholds = _load_thresholds(thresholds_path, thresholds_bytes)
    return Catalog(
        platforms=platforms,
        generators=generators,
        layers=layers,
        coming_later=coming_later,
        presets=presets,
        thresholds=thresholds,
        thresholds_bytes=thresholds_bytes,
    )


def _load_platforms(directory: Path) -> tuple[PlatformDoc, ...]:
    if not directory.is_dir():
        raise CatalogError(f"Missing platform rules directory: {directory}")
    found: list[PlatformDoc] = []
    seen: set[str] = set()
    for path in sorted(directory.glob("*.yaml")):
        raw = _read_yaml(path)
        platform_id = _required_str(path, raw, "id")
        if platform_id in seen:
            raise CatalogError(f"Duplicate platform id {platform_id}")
        seen.add(platform_id)
        rules_raw = raw.get("rules")
        if not isinstance(rules_raw, list) or not rules_raw:
            raise CatalogError(f"{path} needs a non-empty rules list")
        rules: list[RuleDoc] = []
        for item in rules_raw:
            rule_map = _as_dict(path, item)
            rules.append(
                RuleDoc(
                    id=_required_str(path, rule_map, "id"),
                    title=_required_str(path, rule_map, "title"),
                    value=rule_map.get("value"),
                    source_url=_required_optional_str(path, rule_map, "source_url"),
                    last_verified=_required_date(path, rule_map, "last_verified"),
                    note=_optional_present_str(path, rule_map, "note"),
                )
            )
        found.append(
            PlatformDoc(
                id=platform_id,
                label=_required_str(path, raw, "label"),
                source_url=_required_optional_str(path, raw, "source_url"),
                last_verified=_required_date(path, raw, "last_verified"),
                rules=tuple(rules),
            )
        )
    if not found:
        raise CatalogError(f"No platform rule files in {directory}")
    return tuple(found)


def _load_generators(directory: Path) -> tuple[GeneratorDoc, ...]:
    if not directory.is_dir():
        raise CatalogError(f"Missing generators directory: {directory}")
    found: list[GeneratorDoc] = []
    seen: set[str] = set()
    for path in sorted(directory.glob("*.yaml")):
        raw = _read_yaml(path)
        generator_id = _required_str(path, raw, "id")
        if generator_id in seen:
            raise CatalogError(f"Duplicate generator id {generator_id}")
        seen.add(generator_id)
        templates_raw = raw.get("templates")
        if not isinstance(templates_raw, list) or not templates_raw:
            raise CatalogError(f"{path} needs a non-empty templates list")
        templates: list[TemplateDoc] = []
        for item in templates_raw:
            template_map = _as_dict(path, item)
            body = template_map.get("body")
            if body is not None and not isinstance(body, str):
                raise CatalogError(f"{path} template body must be a string or null")
            templates.append(
                TemplateDoc(
                    id=_required_str(path, template_map, "id"),
                    title=_required_str(path, template_map, "title"),
                    body=body,
                    source_url=_required_optional_str(path, template_map, "source_url"),
                    last_verified=_required_date(path, template_map, "last_verified"),
                    note=_optional_present_str(path, template_map, "note"),
                )
            )
        found.append(
            GeneratorDoc(
                id=generator_id,
                label=_required_str(path, raw, "label"),
                templates=tuple(templates),
            )
        )
    if not found:
        raise CatalogError(f"No generator files in {directory}")
    return tuple(found)


def _load_layers(path: Path) -> tuple[tuple[LayerDoc, ...], tuple[ComingLaterDoc, ...]]:
    raw = _read_yaml(path)
    layers_raw = raw.get("layers")
    later_raw = raw.get("coming_later")
    if not isinstance(layers_raw, list) or not isinstance(later_raw, list):
        raise CatalogError(f"{path} needs layers and coming_later lists")
    layers: list[LayerDoc] = []
    for item in layers_raw:
        layer_map = _as_dict(path, item)
        implemented = layer_map.get("implemented")
        if not isinstance(implemented, bool):
            raise CatalogError(f"{path} layer implemented must be a boolean")
        layers.append(
            LayerDoc(
                id=_required_str(path, layer_map, "id"),
                title=_required_str(path, layer_map, "title"),
                implemented=implemented,
            )
        )
    later: list[ComingLaterDoc] = []
    for item in later_raw:
        later_map = _as_dict(path, item)
        later.append(
            ComingLaterDoc(
                id=_required_str(path, later_map, "id"),
                title=_required_str(path, later_map, "title"),
            )
        )
    return tuple(layers), tuple(later)


def _load_presets(path: Path, layer_ids: set[str]) -> tuple[PresetDoc, ...]:
    raw = _read_yaml(path)
    presets_raw = raw.get("presets")
    if not isinstance(presets_raw, list) or not presets_raw:
        raise CatalogError(f"{path} needs a presets list")
    presets: list[PresetDoc] = []
    for item in presets_raw:
        preset_map = _as_dict(path, item)
        layers = _str_list(path, preset_map.get("layers"), "layers")
        unknown = [layer for layer in layers if layer not in layer_ids]
        if unknown:
            raise CatalogError(f"{path} preset references unknown layers: {', '.join(unknown)}")
        presets.append(
            PresetDoc(
                id=_required_str(path, preset_map, "id"),
                label=_required_str(path, preset_map, "label"),
                description=_required_str(path, preset_map, "description"),
                layers=layers,
            )
        )
    return tuple(presets)


def _load_thresholds(path: Path, raw_bytes: bytes) -> dict[str, object]:
    loaded = yaml.safe_load(raw_bytes)
    data = _as_dict(path, loaded)
    if "calibrated" not in data or "eval_run_id" not in data:
        raise CatalogError(f"{path} must include calibrated and eval_run_id")
    calibrated = data["calibrated"]
    eval_run_id = data["eval_run_id"]
    if not isinstance(calibrated, bool):
        raise CatalogError(f"{path} calibrated must be a boolean")
    if eval_run_id is not None and not isinstance(eval_run_id, str):
        raise CatalogError(f"{path} eval_run_id must be a string or null")
    if calibrated and not eval_run_id:
        raise CatalogError(f"{path} cannot be calibrated without an eval run id")
    return data


def _read_yaml(path: Path) -> dict[str, object]:
    if not path.is_file():
        raise CatalogError(f"Missing config file: {path}")
    loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    return _as_dict(path, loaded)


def _as_dict(path: Path, raw: object) -> dict[str, object]:
    if not isinstance(raw, dict):
        raise CatalogError(f"{path} must be a mapping")
    out: dict[str, object] = {}
    for key, value in raw.items():
        if not isinstance(key, str):
            raise CatalogError(f"{path} has a non-string key")
        out[key] = value
    return out


def _required_str(path: Path, raw: dict[str, object], field: str) -> str:
    if field not in raw:
        raise CatalogError(f"{path} is missing {field}")
    value = raw[field]
    if not isinstance(value, str) or not value.strip():
        raise CatalogError(f"{path} field {field} must be a non-empty string")
    return value


def _required_optional_str(path: Path, raw: dict[str, object], field: str) -> str | None:
    if field not in raw:
        raise CatalogError(f"{path} is missing {field}")
    return _optional_str(path, raw[field], field)


def _optional_present_str(path: Path, raw: dict[str, object], field: str) -> str | None:
    if field not in raw:
        return None
    return _optional_str(path, raw[field], field)


def _optional_str(path: Path, value: object, field: str) -> str | None:
    if value is None:
        return None
    if isinstance(value, str):
        return value
    raise CatalogError(f"{path} field {field} must be a string or null")


def _required_date(path: Path, raw: dict[str, object], field: str) -> str | None:
    if field not in raw:
        raise CatalogError(f"{path} is missing {field}")
    value = raw[field]
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, str) and value.strip():
        return value
    raise CatalogError(f"{path} field {field} must be a date, string, or null")


def _str_list(path: Path, value: object, field: str) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise CatalogError(f"{path} field {field} must be a list of strings")
    items: list[str] = []
    for item in value:
        if not isinstance(item, str):
            raise CatalogError(f"{path} field {field} must be a list of strings")
        items.append(item)
    return tuple(items)
