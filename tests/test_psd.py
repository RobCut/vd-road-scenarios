import json
from pathlib import Path

import numpy as np
import pytest

from roadprofile import iso8608_psd
from roadprofile.errors import InvalidClassError, InvalidParameterError

REF = json.loads(
    (Path(__file__).parent / "reference" / "matlab_reference.json").read_text(encoding="utf-8-sig")
)


@pytest.mark.parametrize("case", REF["psd"], ids=lambda c: c["road_class"])
def test_matches_matlab(case):
    G = iso8608_psd(case["road_class"], case["n"])
    np.testing.assert_allclose(G, case["G"], rtol=1e-12, atol=0)


def test_class_a_at_reference_frequency():
    assert iso8608_psd("a", 0.1) == pytest.approx(16e-6, rel=1e-12, abs=0)


def test_unknown_class():
    with pytest.raises(InvalidClassError):
        iso8608_psd("Z", 0.1)


@pytest.mark.parametrize("n", [0, -0.1, np.inf, np.nan, [0.1, 0]])
def test_invalid_frequency(n):
    with pytest.raises(InvalidParameterError):
        iso8608_psd("A", n)