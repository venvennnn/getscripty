import hashlib
import json

from scripty_api.pipeline_contract import PIPELINE_VERSION


def config_hash(
    *,
    layers: list[str],
    generator_target: str | None,
    destinations: list[str],
    thresholds_bytes: bytes,
) -> str:
    payload = {
        "destinations": sorted(destinations),
        "generator_target": generator_target,
        "layers": sorted(layers),
        "pipeline": PIPELINE_VERSION,
        "thresholds_sha256": hashlib.sha256(thresholds_bytes).hexdigest(),
    }
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()
