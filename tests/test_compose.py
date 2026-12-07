import json
from pathlib import Path

import numpy as np
import pytest

from roadprofile import Composition, Segment, compose, iso8608_profile, sine
from roadprofile.errors import (
    InvalidParameterError,
    InvalidSegmentError,
    UnknownPatternError,
)
from roadprofile.iso8608 import iso8608_lines
from roadprofile.narrowband import COBBLESTONE_BANDWIDTH, narrow_band_lines
from roadprofile.synthesis import spectral_synthesis

REF = json.loads(
    (Path(__file__).parent / "reference" / "matlab_reference.json").read_text(encoding="utf-8-sig")
)["compose"]


def test_matches_matlab_reference():
    """Random segments are rebuilt from the stored uniforms; the rest comes from compose."""
    dx = REF["dx"]
    expected = np.zeros(round(REF["L"] / dx))
    deterministic = []
    for seg in REF["segments"]:
        if seg["Type"] == "sine":
            deterministic.append(Segment(seg["Start"], seg["Stop"], "sine", tuple(seg["Params"])))
        elif seg["Type"] == "bump":
            deterministic.append(Segment(seg["Start"], seg["Stop"], "bump", tuple(seg["Params"])))
    rand = {r["segment_index"]: r for r in REF["random_segments"]}

    iso, cobble = REF["segments"][0], REF["segments"][2]
    i0, i1 = round(iso["Start"] / dx), round(iso["Stop"] / dx)
    k, amp = iso8608_lines(i1 - i0, dx, iso["Params"][0], 0.011, 2.83)
    expected[i0:i1] += spectral_synthesis(i1 - i0, k, amp, np.array(rand[0]["u"]))
    i0, i1 = round(cobble["Start"] / dx), round(cobble["Stop"] / dx)
    k, amp = narrow_band_lines(
        i1 - i0, dx, cobble["Params"][0], cobble["Params"][1], COBBLESTONE_BANDWIDTH, "cobblestone"
    )
    expected[i0:i1] += spectral_synthesis(i1 - i0, k, amp, np.array(rand[2]["u"]))

    only_deterministic = compose(REF["L"], dx, deterministic)
    np.testing.assert_allclose(
        only_deterministic.z + expected, REF["z"], rtol=0, atol=1e-12
    )


def test_empty_is_flat():
    p = compose(10, 0.1, [])
    assert isinstance(p, Composition)
    assert p.z.size == 100 and not p.z.any() and p.segments == ()


def test_segments_tile_on_indices_and_overlaps_sum():
    a = Segment(0, 5, "flat", (1.0,))
    b = Segment(5, 10, "flat", (2.0,))
    p = compose(10, 0.1, [a, b])
    assert np.all(p.z[:50] == 1) and np.all(p.z[50:] == 2)
    overlap = compose(10, 0.1, [Segment(0, 10, "flat", (1.0,)), Segment(5, 10, "flat", (2.0,))])
    assert np.all(overlap.z[:50] == 1) and np.all(overlap.z[50:] == 3)


def test_gap_stays_zero():
    p = compose(10, 0.1, [Segment(2, 3, "flat", (1.0,))])
    assert p.z[19] == 0 and p.z[20] == 1 and p.z[29] == 1 and p.z[30] == 0


def test_bump_position_is_relative_to_the_segment():
    p = compose(100, 0.01, [Segment(50, 60, "bump", (0.05, 2, 0))])
    assert p.x[np.argmax(p.z)] == pytest.approx(51)  # Start + W/2


def test_keyword_options_are_passed():
    p = compose(10, 0.01, [Segment(0, 10, "sine", (0.5, 0.01), {"phase": 0.3})])
    np.testing.assert_allclose(p.z, sine(10, 0.01, 0.5, 0.01, phase=0.3).z)


def test_remove_mean():
    p = compose(10, 0.1, [Segment(0, 10, "flat", (1.0,))], remove_mean=True)
    assert np.all(np.abs(p.z) < 1e-12)


STOCH = [
    Segment(0, 30, "iso8608", ("C",)),
    Segment(30, 45, "cobblestone", (0.005, 0.5)),
    Segment(45, 55, "belgian_block", (0.004, 0.5)),
]


def test_seed_makes_composition_reproducible_and_records_seeds():
    a = compose(60, 0.05, STOCH, seed=11)
    b = compose(60, 0.05, STOCH, seed=11)
    c = compose(60, 0.05, STOCH, seed=12)
    np.testing.assert_array_equal(a.z, b.z)
    assert not np.array_equal(a.z, c.z)
    seeds = [s.seed_used for s in a.segments]
    assert all(isinstance(s, int) and 1 <= s < 2**31 for s in seeds)
    assert len(set(seeds)) == 3


def test_replay_from_returned_segments():
    a = compose(60, 0.05, STOCH, seed=11)
    replay = compose(60, 0.05, a.segments)  # no global seed
    np.testing.assert_array_equal(a.z, replay.z)


def test_without_seed_realizations_differ():
    a = compose(60, 0.05, STOCH)
    b = compose(60, 0.05, STOCH)
    assert not np.array_equal(a.z, b.z)


def test_segment_can_be_regenerated_alone():
    a = compose(60, 0.05, STOCH, seed=11)
    seed0 = a.segments[0].seed_used
    solo = iso8608_profile(30, 0.05, "C", seed=seed0)
    np.testing.assert_array_equal(a.z[:600], solo.z)


def test_deterministic_segments_have_no_seed():
    p = compose(10, 0.1, [Segment(0, 10, "flat")])
    assert p.segments[0].seed_used is None


def test_input_segments_are_not_modified():
    segs = [Segment(0, 30, "iso8608", ("C",))]
    compose(60, 0.05, segs, seed=1)
    assert segs[0].seed_used is None


@pytest.mark.parametrize("seg, error", [
    (Segment(0, 5, "nope"), UnknownPatternError),
    (Segment(np.nan, 5, "flat"), InvalidSegmentError),
    (Segment(0, np.inf, "flat"), InvalidSegmentError),
    (Segment("a", 5, "flat"), InvalidSegmentError),  # pyright: ignore[reportArgumentType]
    (Segment(-1, 5, "flat"), InvalidSegmentError),
    (Segment(0, 11, "flat"), InvalidSegmentError),  # beyond the road
    (Segment(5, 5, "flat"), InvalidSegmentError),
    (Segment(6, 5, "flat"), InvalidSegmentError),
    (Segment(0, 0.04, "flat"), InvalidSegmentError),  # snaps to an empty range
    (Segment(0, 0.3, "bump", (1, 0.2, 0)), InvalidSegmentError),  # width < 4*dx
    (Segment(0, 5, "sine", (50, 1)), InvalidSegmentError),  # above Nyquist
    (Segment(0, 5, "sine", ()), InvalidSegmentError),  # missing arguments
    (Segment(0, 5, "iso8608", ("C",), {"seed": 3}), InvalidSegmentError),
    (Segment(0, 5, "iso8608", ("Z",)), InvalidSegmentError),  # unknown class
])
def test_invalid_segments(seg, error):
    with pytest.raises(error):
        compose(10, 0.1, [seg])


def test_pattern_error_is_the_cause_and_index_is_in_the_message():
    with pytest.raises(InvalidSegmentError, match="Segment 1") as info:
        compose(10, 0.1, [Segment(0, 5, "flat"), Segment(0, 0.3, "bump", (1, 0.2, 0))])
    assert info.value.__cause__ is not None
    assert info.value.code == "roadprofile:invalidSegment"


def test_invalid_global_seed():
    with pytest.raises(InvalidParameterError):
        compose(10, 0.1, [], seed=-1)