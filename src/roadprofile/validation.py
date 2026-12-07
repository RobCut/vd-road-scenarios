"""Argument checks shared by all patterns"""

import math
from numbers import Integral, Real

import numpy as np

from roadprofile.errors import InvalidFrequencyError, InvalidParameterError


def scalar(name: str, value: object, *, positive: bool = False, non_negative: bool = False) -> float:
    """Return value as a finite float, optionally > 0 or >= 0."""
    if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(value):
        raise InvalidParameterError(f"{name} must be a finite number, got {value!r}.")
    if positive and value <= 0:
        raise InvalidParameterError(f"{name} must be positive, got {value}.")
    if non_negative and value < 0:
        raise InvalidParameterError(f"{name} must be non-negative, got {value}.")
    return float(value)


def vector(name: str, value: object, *, positive: bool = False, non_negative: bool = False) -> np.ndarray:
    """Return value as a non-empty 1-D array of finite floats."""
    try:
        arr = np.asarray(value, dtype=float)
    except (TypeError, ValueError):
        raise InvalidParameterError(f"{name} must be a numeric vector.") from None
    if arr.ndim != 1 or arr.size == 0 or not np.isfinite(arr).all():
        raise InvalidParameterError(f"{name} must be a non-empty 1-D vector of finite numbers.")
    if positive and (arr <= 0).any():
        raise InvalidParameterError(f"{name} must be positive.")
    if non_negative and (arr < 0).any():
        raise InvalidParameterError(f"{name} must be non-negative.")
    return arr


def below_nyquist(name: str, freq: float | np.ndarray, dx: float) -> None:
    """Raise if any spatial frequency (cycles/m) reaches Nyquist (DESIGN §8)."""
    nyquist = 1 / (2 * dx)
    if np.max(freq) >= nyquist:
        raise InvalidFrequencyError(
            f"{name} {np.max(freq):g} cycles/m reaches Nyquist {nyquist:g} (dx = {dx:g} m)."
        )


def seed(value: object) -> int | None:
    """Return value as a non-negative int, or None (fresh entropy)."""
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, Integral) or value < 0:
        raise InvalidParameterError(f"seed must be a non-negative integer, got {value!r}.")
    return int(value)