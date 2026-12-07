"""ISO 8608 random road profile."""

import math
from numbers import Integral

import numpy as np

from roadprofile.errors import EmptyBandError, InvalidParameterError
from roadprofile.grid import sample_grid
from roadprofile.profile import Profile
from roadprofile.psd import iso8608_psd
from roadprofile.synthesis import spectral_synthesis


def iso8608_lines(
        n_samples: int, dx: float, road_class: str, n_min: float, n_max: float
) -> tuple[np.ndarray, np.ndarray]:
    """Indices and FFT coefficients of the lines inside [n_min, n_max]."""
    dn = 1 / (n_samples * dx)
    k = np.arange(1, (n_samples + 1) // 2)  # no DC, no Nyquist
    n = k * dn
    in_band = (n >= n_min) & (n <= n_max)
    if not in_band.any():
        raise EmptyBandError(
            f"No spectral line in [{n_min}, {n_max}] cycles/m (resolution {dn:g})."
        )
    G = iso8608_psd(road_class, n[in_band])
    return k[in_band], np.sqrt(G * dn / 2)


def iso8608_profile(
        length: float,
        dx: float,
        road_class: str,
        *,
        seed: int | None = None,
        n_min: float = 0.011,
        n_max: float = 2.83,
) -> Profile:
    """Zero-mean profile of the given class; n_max=inf means up to Nyquist."""
    if seed is not None and(
        isinstance(seed, bool) or not isinstance(seed, Integral) or seed < 0
    ):
        raise InvalidParameterError(f"seed must be a non-negative integer, got {seed!r}.")
    if not (math.isfinite(n_min) and n_min >= 0):
        raise InvalidParameterError(f"n_min must be finite and non-negative, got {n_min}.")
    if not n_max > 0:  # also rejects NaN
        raise InvalidParameterError(f"n_max must be positive, got {n_max}.")

    x, n_samples = sample_grid(length, dx, 4)
    k, amp = iso8608_lines(n_samples, dx, road_class, n_min, n_max)
    u = np.random.default_rng(seed).random(k.size)  # local generator
    return Profile(x, spectral_synthesis(n_samples, k, amp, u), dx)