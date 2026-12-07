"""Combine several patterns into one road scenario (DESIGN §13)."""

import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from numbers import Real
from typing import Any

import numpy as np

from roadprofile.errors import InvalidSegmentError, RoadProfileError, UnknownPatternError
from roadprofile.features import bump, crest, edge, flat, kink, pothole, step, valley
from roadprofile.grid import sample_grid
from roadprofile.iso8608 import iso8608_profile
from roadprofile.narrowband import belgian_block, cobblestone
from roadprofile.periodic import chirp, multi_sine, sine, washboard
from roadprofile.profile import Profile
from roadprofile.validation import seed as check_seed

DETERMINISTIC: dict[str, Callable[..., Profile]] = {
    "sine": sine,
    "washboard": washboard,
    "chirp": chirp,
    "multi_sine": multi_sine,
    "bump": bump,
    "pothole": pothole,
    "crest": crest,
    "valley": valley,
    "edge": edge,
    "step": step,
    "kink": kink,
    "flat": flat,
}
STOCHASTIC: dict[str, Callable[..., Profile]] = {
    "iso8608": iso8608_profile,
    "cobblestone": cobblestone,
    "belgian_block": belgian_block,
}
SEED_MAX = 2**31  # derived seeds are drawn in [1, 2**31 - 1]


@dataclass(frozen=True)
class Segment:
    """A pattern placed on [start, stop] (m).

    params are the positional arguments after (length, dx), options the keyword
    ones. seed_used is filled by compose for stochastic patterns; when present
    in the input it is used as is (replay).
    """

    start: float
    stop: float
    type: str
    params: tuple[Any, ...] = ()
    options: Mapping[str, Any] = field(default_factory=dict)
    seed_used: int | None = None


@dataclass(frozen=True, eq=False)
class Composition(Profile):
    """Profile plus the segments that produced it, with the seeds actually used."""

    segments: tuple[Segment, ...] = ()


def _check_segment(k: int, seg: Segment) -> None:
    for name in ("start", "stop"):
        value = getattr(seg, name)
        if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(value):
            raise InvalidSegmentError(
                f"Segment {k} has invalid {name} (must be a finite number), got {value!r}."
            )
    if seg.type not in DETERMINISTIC and seg.type not in STOCHASTIC:
        raise UnknownPatternError(f"Segment {k} has unknown type {seg.type!r}.")


def compose(
    length: float,
    dx: float,
    segments: Sequence[Segment],
    *,
    remove_mean: bool = False,
    seed: int | None = None,
) -> Composition:
    """Sum the segments on a common grid; uncovered regions stay at zero.

    A segment covers samples i0 .. i1-1 with i0 = round(start/dx) and
    i1 = round(stop/dx); the pattern receives length (i1 - i0)*dx, and any
    position it takes is relative to the segment start.
    """
    x, n = sample_grid(length, dx, 2)
    global_seed = check_seed(seed)
    rng = np.random.default_rng(global_seed)
    z = np.zeros(n)
    out: list[Segment] = []

    for k, seg in enumerate(segments):
        _check_segment(k, seg)
        i0 = math.floor(seg.start / dx + 0.5)
        i1 = math.floor(seg.stop / dx + 0.5)
        if i0 < 0 or i1 > n or i0 >= i1:
            raise InvalidSegmentError(
                f"Segment {k} has invalid index range [{i0}, {i1}] for N = {n}."
            )
        seg_length = (i1 - i0) * dx
        seg_out = seg
        try:
            if seg.type in STOCHASTIC:
                if any(str(key).lower() == "seed" for key in seg.options):
                    raise InvalidSegmentError(
                        "Use compose(..., seed=S) or seed_used, not seed in options."
                    )
                derived = int(rng.integers(1, SEED_MAX))  # always drawn: keeps later seeds stable
                if seg.seed_used is not None:
                    derived = check_seed(seg.seed_used)  # replay
                part = STOCHASTIC[seg.type](
                    seg_length, dx, *seg.params, **seg.options, seed=derived
                )
                seg_out = replace(seg, seed_used=derived)
            else:
                part = DETERMINISTIC[seg.type](seg_length, dx, *seg.params, **seg.options)
        except RoadProfileError as exc:
            raise InvalidSegmentError(f"Segment {k} ({seg.type}) failed: {exc}") from exc
        except TypeError as exc:  # wrong number or name of arguments
            raise InvalidSegmentError(f"Segment {k} ({seg.type}) failed: {exc}") from exc
        z[i0:i1] += part.z
        out.append(seg_out)

    if remove_mean:
        z -= z.mean()
    return Composition(x, z, dx, tuple(out))