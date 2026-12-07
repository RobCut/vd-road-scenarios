import json
from pathlib import Path

import numpy as np
import pytest

from roadprofile import chirp, multi_sine, sine, washboard
from roadprofile.errors import (
    InvalidFrequencyError,
    InvalidLengthError,
    InvalidParameterError,
)

REF = json.loads(
    (Path(__file__).parent / "reference" / "matlab_reference.json").read_text(encoding="utf-8-sig")
)
FUNCTIONS = {"sine": sine, "washboard": washboard, "chirp": chirp, "multiSine": multi_sine}


def call_like_matlab(func, args):
    """MATLAB arguments: L, dx, positional values, then 'Name', value pairs."""
    length, dx, *rest = args
    split = next((i for i, a in enumerate(rest) if isinstance(a, str)), len(rest))
    options = {rest[i].lower(): rest[i + 1] for i in range(split, len(rest), 2)}
    return func(length, dx, *rest[:split], **options)


CASES = [c for c in REF["deterministic"] if c["pattern"] in FUNCTIONS]


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["pattern"])
def test_matches_matlab(case):
    p = call_like_matlab(FUNCTIONS[case["pattern"]], case["args"])
    np.testing.assert_allclose(p.z, case["z"], rtol=0, atol=1e-12)


def test_sine_shape():
    p = sine(10, 0.01, 0.5, 0.02)  # period 2 m
    assert p.x.size == p.z.size == 1000
    assert p.z[0] == 0
    assert p.z[50] == pytest.approx(0.02)  # quarter period (0.5 m): the peak
    assert p.z[100] == pytest.approx(0, abs=1e-15)  # half period (1 m)
    assert p.z.max() <= 0.02


def test_sine_phase():
    p = sine(1, 0.01, 1, 1, phase=np.pi / 2)
    assert p.z[0] == pytest.approx(1)


def test_washboard_is_a_sine():
    np.testing.assert_array_equal(
        washboard(10, 0.01, 0.02, 0.5).z, sine(10, 0.01, 2, 0.02).z
    )


def test_chirp_with_equal_frequencies_is_a_sine():
    np.testing.assert_allclose(
        chirp(10, 0.01, 1, 1, 0.02).z, sine(10, 0.01, 1, 0.02).z, atol=1e-15
    )


def test_chirp_frequency_grows_linearly():
    p = chirp(100, 0.01, 0.1, 2, 1)
    crossings = np.flatnonzero(np.diff(np.sign(p.z)) != 0)  # two per cycle
    start = np.count_nonzero(crossings < 1000)  # first 10 m
    end = np.count_nonzero(crossings >= 9000)  # last 10 m
    assert 2 * 10 * 0.2 * 0.9 < start < 2 * 10 * 0.3 * 1.1  # f ~ 0.1 -> 0.3 cycles/m
    assert 2 * 10 * 1.8 * 0.95 < end < 2 * 10 * 2.0 * 1.05  # f ~ 1.8 -> 2.0 cycles/m


def test_multi_sine_is_the_sum():
    p = multi_sine(10, 0.01, [0.2, 1], [0.01, 0.002], phase=[0, 1])
    expected = sine(10, 0.01, 0.2, 0.01).z + sine(10, 0.01, 1, 0.002, phase=1).z
    np.testing.assert_allclose(p.z, expected, atol=1e-15)


def test_multi_sine_single_component_is_a_sine():
    np.testing.assert_array_equal(
        multi_sine(10, 0.01, [0.5], [0.02]).z, sine(10, 0.01, 0.5, 0.02).z
    )


@pytest.mark.parametrize("call, error", [
    (lambda: sine(10, 0.1, 5, 1), InvalidFrequencyError),  # Nyquist is 5
    (lambda: sine(10, 0.1, 6, 1), InvalidFrequencyError),
    (lambda: chirp(10, 0.1, 1, 5, 1), InvalidFrequencyError),
    (lambda: multi_sine(10, 0.1, [1, 5], [1, 1]), InvalidFrequencyError),
    (lambda: washboard(10, 0.1, 1, 0.2), InvalidFrequencyError),
    (lambda: sine(0.05, 0.1, 1, 1), InvalidLengthError),  # N < 2
    (lambda: sine(10, 0.1, 0, 1), InvalidParameterError),
    (lambda: sine(10, 0.1, 1, -1), InvalidParameterError),
    (lambda: sine(10, 0.1, 1, 1, phase=np.inf), InvalidParameterError),
    (lambda: sine(10, 0.1, "a", 1), InvalidParameterError),  # pyright: ignore[reportArgumentType]
    (lambda: sine(10, 0.1, True, 1), InvalidParameterError),
    (lambda: sine(np.inf, 0.1, 1, 1), InvalidParameterError),
    (lambda: washboard(10, 0.1, 1, 0), InvalidParameterError),
    (lambda: chirp(10, 0.1, 0, 1, 1), InvalidParameterError),
    (lambda: multi_sine(10, 0.1, [1, 2], [1]), InvalidParameterError),
    (lambda: multi_sine(10, 0.1, [1, 2], [1, 1], phase=[0]), InvalidParameterError),
    (lambda: multi_sine(10, 0.1, [], []), InvalidParameterError),
    (lambda: multi_sine(10, 0.1, [[1, 2]], [[1, 1]]), InvalidParameterError),
])
def test_errors(call, error):
    with pytest.raises(error):
        call()