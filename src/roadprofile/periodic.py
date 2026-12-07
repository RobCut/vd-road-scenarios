"""Deterministic periodic patterns: sine, washboard, chirp, multi_sine."""

import numpy as np
from numpy.typing import ArrayLike

from roadprofile.errors import InvalidParameterError
from roadprofile.grid import sample_grid
from roadprofile.profile import Profile
from roadprofile.validation import below_nyquist, scalar, vector


def sine(length: float, dx: float, freq: float, amplitude: float, *, phase: float = 0.0) -> Profile:
    """z = amplitude * sin(2*pi*freq*x + phase); freq in cycles/m."""
    freq = scalar("freq", freq, positive=True)
    amplitude = scalar("amplitude", amplitude, non_negative=True)
    phase = scalar("phase", phase)
    x, _ = sample_grid(length, dx, 2)
    below_nyquist("freq", freq, dx)
    return Profile(x, amplitude * np.sin(2 * np.pi * freq * x + phase), dx)


def washboard(
    length: float, dx: float, amplitude: float, wavelength: float, *, phase: float = 0.0
) -> Profile:
    """Sine described by its wavelength in m instead of its frequency."""
    wavelength = scalar("wavelength", wavelength, positive=True)
    return sine(length, dx, 1 / wavelength, amplitude, phase=phase)


def chirp(
    length: float, dx: float, f0: float, f1: float, amplitude: float, *, phase: float = 0.0
) -> Profile:
    """Linear sweep from f0 at x = 0 to f1 at x = length (cycles/m)."""
    f0 = scalar("f0", f0, positive=True)
    f1 = scalar("f1", f1, positive=True)
    amplitude = scalar("amplitude", amplitude, non_negative=True)
    phase = scalar("phase", phase)
    x, _ = sample_grid(length, dx, 2)
    below_nyquist("chirp frequency", max(f0, f1), dx)
    cycles = f0 * x + (f1 - f0) * x**2 / (2 * length)
    return Profile(x, amplitude * np.sin(2 * np.pi * cycles + phase), dx)


def multi_sine(
    length: float,
    dx: float,
    freqs: ArrayLike,
    amps: ArrayLike,
    *,
    phase: ArrayLike | None = None,
) -> Profile:
    """Sum of sines with independent frequencies, amplitudes and phases."""
    f = vector("freqs", freqs, positive=True)
    a = vector("amps", amps, non_negative=True)
    ph = np.zeros(f.size) if phase is None else vector("phase", phase)
    if not f.size == a.size == ph.size:
        raise InvalidParameterError(
            f"freqs, amps and phase need the same length (got {f.size}, {a.size}, {ph.size})."
        )
    x, _ = sample_grid(length, dx, 2)
    below_nyquist("frequency", f, dx)
    terms = a * np.sin(2 * np.pi * np.outer(x, f) + ph)  # one column per sine
    return Profile(x, terms.sum(axis=1), dx)