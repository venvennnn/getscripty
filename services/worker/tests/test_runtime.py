import pytest

from scripty_api.pipeline_contract import NOT_IMPLEMENTED_MESSAGE
from scripty_api.settings import get_settings
from scripty_worker.detectors.base import detector
from scripty_worker.runtime import get_runtime


@pytest.fixture(autouse=True)
def _reset_settings():
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_cpu_runtime_does_not_claim_models_are_loaded():
    runtime = get_runtime()
    described = runtime.describe()
    assert described["kind"] == "cpu"
    assert described["models"] == "not loaded"


def test_gpu_runtime_refuses_to_start(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("RUNTIME", "gpu")
    monkeypatch.setenv("GPU_PROVIDER", "modal")
    get_settings.cache_clear()
    with pytest.raises(RuntimeError, match="not available"):
        get_runtime()


def test_detector_does_not_invent_output():
    with pytest.raises(NotImplementedError, match="No output was produced"):
        detector().run("video")


def test_stub_stage_message_is_explicit():
    assert "not implemented" in NOT_IMPLEMENTED_MESSAGE.lower()
    assert "no findings" in NOT_IMPLEMENTED_MESSAGE.lower()
