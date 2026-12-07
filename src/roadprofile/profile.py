"""Common output of every road pattern (DESIGN §6)."""

from dataclasses import dataclass

import numpy as np

@dataclass(frozen=True, eq=False)
class Profile:
    """Road profile: positions x (m), heights z (m), spacing dx (m)."""

    x: np.ndarray
    z: np.ndarray
    dx: float