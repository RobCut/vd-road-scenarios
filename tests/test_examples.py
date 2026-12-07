"""The example scripts run and the PSD figure agrees with ISO 8608."""

import importlib.util
from pathlib import Path

import pytest

pytest.importorskip("matplotlib")
pytest.importorskip("scipy")

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, EXAMPLES / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("name", ["catalog_overview", "iso8608_classes", "psd_comparison"])
def test_example_writes_png(name, tmp_path):
    path = load(name).main(tmp_path)
    assert path.exists() and path.stat().st_size > 10_000


def test_scenario_example_writes_both_pngs(tmp_path):
    for path in load("scenario_showcase").main(tmp_path):
        assert path.exists() and path.stat().st_size > 10_000


def test_welch_estimate_matches_iso8608():
    _, _, ratio = load("psd_comparison").estimate_ratio()
    assert ratio.mean() == pytest.approx(1.0, abs=0.03)
    assert 0.8 < ratio.min() and ratio.max() < 1.2