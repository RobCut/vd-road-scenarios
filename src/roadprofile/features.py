"""Deterministic local features: bump, pothole, crest, valley, edge, step, kink, flat."""

import numpy as np

from roadprofile.errors import InvalidPositionError, InvalidWidthError
from roadprofile.grid import sample_grid
from roadprofile.profile import Profile
from roadprofile.validation import scalar


def _check_window(name: str, dx: float, n_samples: int, width: float, position: float) -> None:
    """Common checks of bump-like features: width >= 4*dx and overlap with the road."""
    if width < 4 * dx:
        raise InvalidWidthError(f"{name} width {width:g} m is less than 4*dx = {4 * dx:g} m.")
    x_end = (n_samples - 1) * dx
    if position + width <= 0 or position >= x_end:
        raise InvalidPositionError(
            f"{name} window [{position:g}, {position + width:g}] does not overlap road [0, {x_end:g}]."
        )


def bump(length: float, dx: float, amplitude: float, width: float, position: float) -> Profile:
    """Versine bump: z = A/2 * (1 - cos(2*pi*(x - position)/width)) on (position, position + width]."""
    amplitude = scalar("amplitude", amplitude, non_negative=True)
    width = scalar("width", width, positive=True)
    position = scalar("position", position)
    x, n = sample_grid(length, dx, 2)
    _check_window("bump", dx, n, width, position)
    z = np.zeros(n)
    inside = (x > position) & (x <= position + width)
    z[inside] = amplitude / 2 * (1 - np.cos(2 * np.pi * (x[inside] - position) / width))
    return Profile(x, z, dx)


def pothole(length: float, dx: float, depth: float, width: float, position: float) -> Profile:
    """A bump turned upside down."""
    p = bump(length, dx, depth, width, position)
    return Profile(p.x, -p.z, dx)


def crest(length: float, dx: float, height: float, width: float, position: float) -> Profile:
    """Triangular ridge of the given height on (position, position + width)."""
    height = scalar("height", height, non_negative=True)
    width = scalar("width", width, positive=True)
    position = scalar("position", position)
    x, n = sample_grid(length, dx, 2)
    _check_window("crest", dx, n, width, position)
    z = np.zeros(n)
    inside = (x > position) & (x < position + width)
    mid = position + width / 2
    z[inside] = height * (1 - np.abs((x[inside] - mid) / (width / 2)))
    return Profile(x, z, dx)


def valley(length: float, dx: float, depth: float, width: float, position: float) -> Profile:
    """A crest turned upside down."""
    p = crest(length, dx, depth, width, position)
    return Profile(p.x, -p.z, dx)


def edge(length: float, dx: float, height: float, start: float, stop: float) -> Profile:
    """Plateau of the given height on [start, stop); zero elsewhere."""
    height = scalar("height", height)
    start = scalar("start", start)
    stop = scalar("stop", stop)
    x, n = sample_grid(length, dx, 2)
    effective_length = n * dx
    if start < 0 or stop > effective_length + 1e-9 * dx or start >= stop:
        raise InvalidPositionError(
            f"edge window [{start:g}, {stop:g}) invalid for road [0, {effective_length:g}]."
        )
    inside = (x >= start) & (x < stop)
    if not inside.any():
        raise InvalidPositionError(f"edge window [{start:g}, {stop:g}) contains no sample (dx = {dx:g}).")
    return Profile(x, height * inside, dx)


def step(length: float, dx: float, height: float, position: float, *, width: float = 0.0) -> Profile:
    """Step of the given height at position; width > 0 smooths it into a logistic ramp."""
    height = scalar("height", height)
    position = scalar("position", position)
    width = scalar("width", width, non_negative=True)
    x, _ = sample_grid(length, dx, 2)
    if width == 0:
        z = height * (x >= position)
    else:
        # logistic 1/(1+exp(-t)) written as tanh: same values, no overflow for large |t|
        t = (x - position) / (width / 8)
        z = height * 0.5 * (1 + np.tanh(t / 2))
    return Profile(x, z, dx)


def kink(length: float, dx: float, position: float, slope_before: float, slope_after: float) -> Profile:
    """Continuous piecewise-linear profile whose slope changes at position."""
    position = scalar("position", position, non_negative=True)
    slope_before = scalar("slope_before", slope_before)
    slope_after = scalar("slope_after", slope_after)
    x, _ = sample_grid(length, dx, 2)
    z = np.where(x < position, slope_before * x, slope_before * position + slope_after * (x - position))
    return Profile(x, z, dx)


def flat(length: float, dx: float, height: float = 0.0) -> Profile:
    """Constant profile."""
    height = scalar("height", height)
    x, n = sample_grid(length, dx, 2)
    return Profile(x, np.full(n, height), dx)