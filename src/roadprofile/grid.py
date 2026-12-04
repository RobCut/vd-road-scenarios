"""Spatial sampling grid shared by all patterns (DESIGN §4)."""

import math

import numpy as np

from roadprofile.errors import InvalidLengthError, InvalidParameterError

def sample_grid(length: float, dx: float, min_samples: int) -> tuple[np.ndarray, int]:
    """Return the positions x (starting at 0) and the number of samples N."""
    for name, value in (("length", length), ("dx", dx)):
        if not (math.isfinite(value) and value > 0):
            raise InvalidParameterError(f"{name} must be finite and positive, got {value}.")
    n_samples = math.floor(length / dx + 0.5)  # MATLAB round, not Python round
    if n_samples < min_samples:
        raise InvalidLengthError(
            f"Profile requires at least {min_samples} samples, got {n_samples}."
        )
    return np.arange(n_samples) * dx, n_samples