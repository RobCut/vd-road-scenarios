import json
from pathlib import Path

import numpy as np
import pytest

from roadprofile import bump, crest, edge, flat, kink, pothole, step, valley
from roadprofile.errors import (
    InvalidLengthError,
    InvalidParameterError,
    InvalidPositionError,
    InvalidWidthError,
)

REF = json.loads(
    (Path(__file__).parent / "reference" / "matlab_reference.json").read_text(encoding="utf-8-sig")
)
FUNCTIONS = {
    "bump": bump,
    "pothole": pothole,
    "crest": crest,
    "valley": valley,
    "edge": edge,
    "step": step,
    "kink": kink,
    "flat": flat,
}


def call_like_matlab(func, args):
    """MATLAB arguments: L, dx, positional values, then 'Name', value pairs."""
    length, dx, *rest = args
    split = next((i for i, a in enumerate(rest) if isinstance(a, str)), len(rest))
    options = {rest[i].lower(): rest[i + 1] for i in range(split, len(rest), 2)}
    return func(length, dx, *rest[:split], **options)


CASES = [c for c in REF["deterministic"] if c["pattern"] in FUNCTIONS]


def test_all_reference_patterns_are_covered():
    assert len(CASES) == 9  # bump, pothole, crest, valley, edge, step x2, kink, flat


@pytest.mark.parametrize("case", CASES, ids=lambda c: f"{c['pattern']}-{len(c['args'])}")
def test_matches_matlab(case):
    p = call_like_matlab(FUNCTIONS[case["pattern"]], case["args"])
    np.testing.assert_allclose(p.z, case["z"], rtol=0, atol=1e-12)


def test_bump_peak_and_support():
    p = bump(10, 0.01, 0.05, 2, 5)  # window (5, 7]
    assert p.z.max() == pytest.approx(0.05)
    assert p.x[np.argmax(p.z)] == pytest.approx(6)  # middle of the window
    assert np.all(p.z[p.x <= 5] == 0)
    assert np.all(p.z[p.x > 7] == 0)
    assert p.z.min() >= 0


def test_pothole_is_minus_bump():
    np.testing.assert_array_equal(pothole(10, 0.01, 0.05, 2, 5).z, -bump(10, 0.01, 0.05, 2, 5).z)


def test_crest_peak_and_valley_sign():
    p = crest(10, 0.01, 0.03, 2, 5)
    assert p.z.max() == pytest.approx(0.03)
    assert p.x[np.argmax(p.z)] == pytest.approx(6)
    np.testing.assert_array_equal(valley(10, 0.01, 0.03, 2, 5).z, -p.z)


def test_bump_partly_outside_the_road_is_cut():
    p = bump(10, 0.01, 0.05, 2, 9)  # window (9, 11], road ends at 9.99
    assert p.z[-1] > 0
    assert p.z.max() < 0.05


def test_edge_is_a_plateau():
    p = edge(10, 0.01, 0.03, 2, 4)
    assert np.count_nonzero(p.z) == 200
    assert p.z[200] == 0.03 and p.z[399] == 0.03 and p.z[400] == 0 and p.z[199] == 0


def test_step_sharp_and_smooth():
    sharp = step(10, 0.01, 0.1, 5)
    assert sharp.z[499] == 0 and sharp.z[500] == 0.1
    smooth = step(10, 0.01, 0.1, 5, width=1)
    assert smooth.z[500] == pytest.approx(0.05)  # logistic midpoint
    assert smooth.z[0] == pytest.approx(0, abs=1e-12)
    assert smooth.z[-1] == pytest.approx(0.1, abs=1e-12)
    assert np.all(np.diff(smooth.z) >= 0)


def test_step_with_tiny_width_does_not_overflow():
    with np.errstate(all="raise"):
        p = step(10, 0.01, 0.1, 5, width=1e-6)
    assert np.isfinite(p.z).all()


def test_kink_is_continuous_with_the_two_slopes():
    p = kink(10, 0.01, 4, 0.02, -0.01)
    assert p.z[400] == pytest.approx(0.08)  # slopeBefore * position
    assert np.diff(p.z)[:399] == pytest.approx(0.02 * 0.01)
    assert np.diff(p.z)[400:] == pytest.approx(-0.01 * 0.01)
    assert abs(p.z[400] - p.z[399] - 0.0002) < 1e-12  # no jump at the kink


def test_flat():
    assert np.all(flat(5, 0.1).z == 0)
    assert np.all(flat(5, 0.1, 0.3).z == 0.3)
    assert flat(5, 0.1).z.size == 50


@pytest.mark.parametrize("call, error", [
    (lambda: bump(10, 0.1, 1, 0.3, 5), InvalidWidthError),  # width < 4*dx = 0.4
    (lambda: crest(10, 0.1, 1, 0.3, 5), InvalidWidthError),
    (lambda: pothole(10, 0.1, 1, 0.3, 5), InvalidWidthError),
    (lambda: valley(10, 0.1, 1, 0.3, 5), InvalidWidthError),
    (lambda: bump(10, 0.1, 1, 1, 10), InvalidPositionError),  # starts after the road
    (lambda: bump(10, 0.1, 1, 1, -1), InvalidPositionError),  # ends at 0: no overlap
    (lambda: crest(10, 0.1, 1, 1, 20), InvalidPositionError),
    (lambda: bump(10, 0.1, -1, 1, 5), InvalidParameterError),  # negative amplitude
    (lambda: pothole(10, 0.1, -1, 1, 5), InvalidParameterError),
    (lambda: crest(10, 0.1, -1, 1, 5), InvalidParameterError),
    (lambda: bump(10, 0.1, 1, 0, 5), InvalidParameterError),
    (lambda: bump(10, 0.1, 1, 1, np.nan), InvalidParameterError),
    (lambda: edge(10, 0.1, 1, -1, 4), InvalidPositionError),
    (lambda: edge(10, 0.1, 1, 4, 11), InvalidPositionError),
    (lambda: edge(10, 0.1, 1, 4, 4), InvalidPositionError),
    (lambda: edge(10, 0.1, 1, 6, 4), InvalidPositionError),
    (lambda: edge(10, 0.1, 1, 4.01, 4.04), InvalidPositionError),  # no sample inside
    (lambda: step(10, 0.1, 1, 5, width=-1), InvalidParameterError),
    (lambda: step(10, 0.1, np.inf, 5), InvalidParameterError),
    (lambda: kink(10, 0.1, -1, 0.1, 0.2), InvalidParameterError),
    (lambda: kink(10, 0.1, 1, 0.1, True), InvalidParameterError),
    (lambda: flat(10, 0.1, np.nan), InvalidParameterError),
    (lambda: flat(0.05, 0.1), InvalidLengthError),
    (lambda: flat(10, 0), InvalidParameterError),
])
def test_errors(call, error):
    with pytest.raises(error):
        call()