import json
from pathlib import Path

import numpy as np
import pytest

from roadprofile import belgian_block, cobblestone
from roadprofile.errors import (
    InvalidFrequencyError,
    InvalidLengthError,
    InvalidParameterError,
)
from roadprofile.grid import sample_grid
from roadprofile.narrowband import (
    BELGIAN_BLOCK_BANDWIDTH,
    COBBLESTONE_BANDWIDTH,
    narrow_band_lines,
)
from roadprofile.synthesis import spectral_synthesis

REF = json.loads(
    (Path(__file__).parent / "reference" / "matlab_reference.json").read_text(encoding="utf-8-sig")
)
CASES = {c["pattern"]: c for c in REF["narrow_band"]}
BANDWIDTH = {"cobblestone": COBBLESTONE_BANDWIDTH, "belgianBlock": BELGIAN_BLOCK_BANDWIDTH}
FUNCTIONS = {"cobblestone": cobblestone, "belgianBlock": belgian_block}


@pytest.mark.parametrize("name", CASES)
def test_matches_matlab_with_same_phases(name):
    c = CASES[name]
    _, n = sample_grid(c["L"], c["dx"], 4)
    k, amp = narrow_band_lines(n, c["dx"], c["rms_height"], c["wavelength"], BANDWIDTH[name], name)
    z = spectral_synthesis(n, k, amp, np.array(c["u"]))
    np.testing.assert_allclose(z, c["z"], rtol=0, atol=1e-12)
    assert np.sqrt(np.mean(z**2)) == pytest.approx(c["rms"], rel=1e-9)


@pytest.mark.parametrize("name", CASES)
def test_rms_is_exact_and_mean_is_zero(name):
    c = CASES[name]
    p = FUNCTIONS[name](c["L"], c["dx"], c["rms_height"], c["wavelength"], seed=7)
    assert np.sqrt(np.mean(p.z**2)) == pytest.approx(c["rms_height"], rel=1e-9)
    assert p.z.mean() == pytest.approx(0, abs=1e-12)


@pytest.mark.parametrize("func, bw", [(cobblestone, 0.15), (belgian_block, 0.30)])
def test_spectrum_is_centred_on_the_wavelength(func, bw):
    p = func(200, 0.05, 0.005, 0.5, seed=1)
    spectrum = np.abs(np.fft.rfft(p.z)) ** 2
    n = np.fft.rfftfreq(p.z.size, 0.05)
    centre = np.sum(n * spectrum) / np.sum(spectrum)
    spread = np.sqrt(np.sum((n - centre) ** 2 * spectrum) / np.sum(spectrum))
    assert centre == pytest.approx(2.0, rel=0.05)  # 1 / 0.5 m
    assert spread == pytest.approx(bw * 2.0, rel=0.1)


def test_belgian_block_is_wider_than_cobblestone():
    c = cobblestone(200, 0.05, 0.005, 0.5, seed=1)
    b = belgian_block(200, 0.05, 0.005, 0.5, seed=1)
    n = np.fft.rfftfreq(c.z.size, 0.05)

    def spread(p):
        s = np.abs(np.fft.rfft(p.z)) ** 2
        mean = np.sum(n * s) / np.sum(s)
        return np.sqrt(np.sum((n - mean) ** 2 * s) / np.sum(s))

    assert spread(b) > 1.5 * spread(c)


def test_seed_reproducible_and_distinct():
    a = cobblestone(20, 0.05, 0.005, 0.5, seed=3)
    b = cobblestone(20, 0.05, 0.005, 0.5, seed=3)
    c = cobblestone(20, 0.05, 0.005, 0.5, seed=4)
    np.testing.assert_array_equal(a.z, b.z)
    assert not np.array_equal(a.z, c.z)


def test_zero_rms_gives_flat_profile():
    assert np.all(cobblestone(20, 0.05, 0, 0.5, seed=1).z == 0)


@pytest.mark.parametrize("call, error", [
    (lambda: cobblestone(2, 0.05, 0.005, 0.5), InvalidLengthError),  # needs >= wavelength/bw = 3.33 m
    (lambda: belgian_block(1, 0.05, 0.005, 0.5), InvalidLengthError),
    (lambda: cobblestone(20, 0.5, 0.005, 0.5), InvalidFrequencyError),  # centre 2 + 3 sigma > Nyquist 1
    (lambda: cobblestone(20, 0.05, -1, 0.5), InvalidParameterError),
    (lambda: cobblestone(20, 0.05, 0.005, 0), InvalidParameterError),
    (lambda: cobblestone(20, 0.05, 0.005, 0.5, seed=-1), InvalidParameterError),
    (lambda: cobblestone(20, 0.05, 0.005, 0.5, seed=1.5), InvalidParameterError),  # pyright: ignore[reportArgumentType]
    (lambda: cobblestone(20, 0.05, 0.005, 0.5, seed=True), InvalidParameterError),
    (lambda: belgian_block(20, 0.05, np.nan, 0.5), InvalidParameterError),
    (lambda: cobblestone(0.1, 0.05, 0.005, 0.5), InvalidLengthError),  # fewer than 4 samples
])
def test_errors(call, error):
    with pytest.raises(error):
        call()