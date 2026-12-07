import json
from pathlib import Path

import numpy as np
import pytest

from roadprofile import iso8608_profile, iso8608_psd
from roadprofile.errors import (
    EmptyBandError,
    InvalidClassError,
    InvalidLengthError,
    InvalidParameterError,
)
from roadprofile.grid import sample_grid
from roadprofile.iso8608 import iso8608_lines
from roadprofile.synthesis import spectral_synthesis

REF = json.loads(
    (Path(__file__).parent / "reference" / "matlab_reference.json").read_text(encoding="utf-8-sig")
)


@pytest.mark.parametrize("case", REF["iso8608"], ids=lambda c: c["road_class"])
def test_matches_matlab_with_same_phases(case):
    _, n_samples = sample_grid(case["L"], case["dx"], 4)
    k, amp = iso8608_lines(
        n_samples, case["dx"], case["road_class"], case["n_min"], float(case["n_max"])
    )
    np.testing.assert_array_equal(k, case["lines"])
    z = spectral_synthesis(n_samples, k, amp, np.array(case["u"]))
    np.testing.assert_allclose(z, case["z"], rtol=0, atol=1e-9)


@pytest.mark.parametrize("dx", [0.05, 0.03])
def test_periodogram_matches_psd(dx):
    p = iso8608_profile(100, dx, "B", seed=42)
    n_samples = p.z.size
    leff = n_samples * dx
    k = np.arange(1, (n_samples + 1) // 2)
    n = k / leff
    power = np.abs(np.fft.fft(p.z) / n_samples) ** 2
    in_band = (n >= 0.011) & (n <= 2.83)
    target = iso8608_psd("B", n[in_band]) / leff / 2
    np.testing.assert_allclose(power[k][in_band], target, rtol=1e-8)
    assert power[k][~in_band].max() < 1e-20


def test_grid_and_zero_mean():
    p = iso8608_profile(100, 0.05, "C", seed=1)
    assert p.x.size == p.z.size == 2000
    assert p.dx == 0.05
    assert abs(p.z.mean()) < 1e-10


def test_seed_is_reproducible():
    a = iso8608_profile(100, 0.05, "B", seed=42)
    b = iso8608_profile(100, 0.05, "B", seed=42)
    c = iso8608_profile(100, 0.05, "B", seed=43)
    np.testing.assert_array_equal(a.z, b.z)
    assert not np.allclose(a.z, c.z)


@pytest.mark.parametrize("seed", [-1, 1.5, "abc", [1, 2], True])
def test_invalid_seed(seed):
    with pytest.raises(InvalidParameterError):
        iso8608_profile(100, 0.05, "B", seed=seed)


@pytest.mark.parametrize("band", [{"n_min": -1}, {"n_min": np.inf}, {"n_max": 0}, {"n_max": np.nan}])
def test_invalid_band(band):
    with pytest.raises(InvalidParameterError):
        iso8608_profile(100, 0.05, "B", **band)


@pytest.mark.parametrize("args, kwargs, error", [
    ((0.1, 0.05, "A"), {}, InvalidLengthError),
    ((100, 0.05, "Z"), {}, InvalidClassError),
    ((100, 0.05, "B"), {"n_min": 20, "n_max": 30}, EmptyBandError),
])
def test_errors(args, kwargs, error):
    with pytest.raises(error):
        iso8608_profile(*args, **kwargs)


def test_class_ratio():
    """Same seed, next class: amplitude x2 (the PSD is x4, amplitude is its root)."""
    previous = iso8608_profile(100, 0.05, "A", seed=1).z
    for road_class in "BCDEFGH":
        current = iso8608_profile(100, 0.05, road_class, seed=1).z
        np.testing.assert_allclose(current, 2 * previous, rtol=1e-10)
        previous = current


@pytest.mark.parametrize("length", [50, 50.05])  # even and odd number of samples
def test_no_dc_and_no_nyquist_line(length):
    p = iso8608_profile(length, 0.05, "E", seed=42, n_max=np.inf)
    n_samples = p.z.size
    spectrum = np.fft.rfft(p.z)
    assert abs(spectrum[0]) < 1e-9  # DC: zero mean
    if n_samples % 2 == 0:
        assert abs(spectrum[n_samples // 2]) < 1e-9  # Nyquist: empty
    assert abs(spectrum[1: (n_samples + 1) // 2]).min() > 0  # every other line is filled