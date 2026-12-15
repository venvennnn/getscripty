"""Where pipeline jobs run.

CPU is the local default. A GPU provider is refused until an adapter exists,
so a mis-set RUNTIME cannot pretend a model ran on a GPU.
"""

import os

from scripty_api.settings import get_settings


class CpuRuntime:
    def describe(self) -> dict[str, str]:
        return {
            "kind": "cpu",
            "device": "cpu",
            "models": "not loaded",
            "note": "Milestone 1 does not load inspection models.",
        }


def get_runtime() -> CpuRuntime:
    settings = get_settings()
    if settings.runtime == "cpu":
        return CpuRuntime()
    provider = os.environ.get("GPU_PROVIDER", "").strip()
    detail = f" Requested provider: {provider}." if provider else ""
    raise RuntimeError(
        "GPU runtime is not available yet. No GPU job was started."
        + detail
        + " Set RUNTIME=cpu for local development."
    )
