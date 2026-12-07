"""Sum of cosines on the FFT grid (DESIGN §2 and §3)."""

import numpy as np


def spectral_synthesis(
        n_samples: int, k: np.ndarray, amp: np.ndarray, u: np.ndarray
) -> np.ndarray:
    """Return z from line indices k, coefficients amp and uniforms u in [0, 1).
    
    Each line is a cosine of amplitude 2*amp and phase 2*pi*u.
    k must exclude DC (0) and the Nyquist line.
    """
    spectrum = np.zeros(n_samples //2 + 1, dtype=complex)
    spectrum[k] = amp * np.exp(2j * np.pi * u)
    # irfft adds the conjugate half and divides by N: undo the division
    return np.fft.irfft(spectrum, n=n_samples) * n_samples