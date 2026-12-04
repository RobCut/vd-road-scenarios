"""ISO 8608 road roughnes spectrum."""

import numpy as np
from numpy.typing import ArrayLike

from roadprofile.errors import InvalidClassError, InvalidParameterError

N0 = 0.1  # reference spatial frequency, cycles/m
# G(N0) in m^3: class A is 16e-6, each following class is 4 times larger
G0 = {name: 16e-6 * 4**i for i, name in enumerate("ABCDEFGH")}


def iso8608_psd(road_class: str, n: ArrayLike) -> np.ndarray:
    """One-sided displacement PSD G(n) in m^3, for n in cycles/m."""
    key = road_class.upper()
    if key not in G0:
        raise InvalidClassError(f"Unknown road roughness class: '{road_class}'.")
    freq = np.asarray(n, dtype=float)
    if not np.all(np.isfinite(freq) & (freq > 0)):
        raise InvalidParameterError("n must be finite and positive.")
    return G0[key] * (freq / N0) ** -2