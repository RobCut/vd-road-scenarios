"""Narrow-band surfaces for proving-ground patterns: cobblestone, belgian_block."""

import numpy as np

from roadprofile.errors import InvalidFrequencyError, InvalidLengthError
from roadprofile.grid import sample_grid
from roadprofile.profile import Profile
from roadprofile.synthesis import spectral_synthesis
from roadprofile.validation import scalar, seed as check_seed

COBBLESTONE_BANDWIDTH = 0.15  # sigma of the Gaussian PSD / centre frequency
BELGIAN_BLOCK_BANDWIDTH = 0.30


def narrow_band_lines(
    n_samples: int, dx: float, rms_height: float, wavelength: float, bandwidth: float, name: str
) -> tuple[np.ndarray, np.ndarray]:
    """Indices and FFT coefficients of a Gaussian PSD centred at 1/wavelength.

    The PSD is normalised so that the profile variance equals rms_height**2.
    """
    length = n_samples * dx
    dn = 1 / length
    n0 = 1 / wavelength
    sigma = bandwidth * n0
    if dn > sigma:
        raise InvalidLengthError(
            f"{name}: length {length:g} m is shorter than wavelength/bandwidth = {1 / sigma:g} m."
        )
    nyquist = 1 / (2 * dx)
    if n0 + 3 * sigma > nyquist:
        raise InvalidFrequencyError(
            f"{name}: wavelength {wavelength:g} m (centre {n0:g} cycles/m, sigma {sigma:g}) "
            f"exceeds Nyquist {nyquist:g} cycles/m."
        )
    k = np.arange(1, (n_samples + 1) // 2)  # no DC, no Nyquist
    envelope = np.exp(-0.5 * ((k * dn - n0) / sigma) ** 2)
    G = rms_height**2 / (dn * envelope.sum()) * envelope
    return k, np.sqrt(G * dn / 2)


def _narrow_band(
    length: float, dx: float, rms_height: float, wavelength: float,
    bandwidth: float, seed: int | None, name: str,
) -> Profile:
    rms_height = scalar("rms_height", rms_height, non_negative=True)
    wavelength = scalar("wavelength", wavelength, positive=True)
    seed = check_seed(seed)
    x, n_samples = sample_grid(length, dx, 4)
    k, amp = narrow_band_lines(n_samples, dx, rms_height, wavelength, bandwidth, name)
    u = np.random.default_rng(seed).random(k.size)
    return Profile(x, spectral_synthesis(n_samples, k, amp, u), dx)


def cobblestone(
    length: float, dx: float, rms_height: float, wavelength: float, *, seed: int | None = None
) -> Profile:
    """Narrow-band surface, relative bandwidth 0.15, RMS equal to rms_height."""
    return _narrow_band(length, dx, rms_height, wavelength, COBBLESTONE_BANDWIDTH, seed, "cobblestone")


def belgian_block(
    length: float, dx: float, rms_height: float, wavelength: float, *, seed: int | None = None
) -> Profile:
    """Narrow-band surface, relative bandwidth 0.30, RMS equal to rms_height."""
    return _narrow_band(length, dx, rms_height, wavelength, BELGIAN_BLOCK_BANDWIDTH, seed, "belgian_block")