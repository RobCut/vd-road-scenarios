"""Welch estimate of a generated profile vs ISO 8608 -> results/psd_comparison.png."""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.signal import welch

import roadprofile as rp


def estimate_ratio(
    length: float = 10_000, dx: float = 0.05, segment: float = 200, road_class: str = "B", seed: int = 1
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return n [cycles/m], Welch PSD and its ratio to ISO 8608 in 0.03-2.5 cycles/m."""
    p = rp.iso8608_profile(length, dx, road_class, seed=seed)
    m = round(segment / dx)
    n, pxx = welch(p.z, fs=1 / dx, window="hann", nperseg=m, noverlap=m // 2, detrend="constant")
    band = (n >= 0.03) & (n <= 2.5)
    n, pxx = n[band], pxx[band]
    return n, pxx, pxx / rp.iso8608_psd(road_class, n)


def main(out_dir: Path) -> Path:
    n, pxx, ratio = estimate_ratio()
    print(f"Estimate/theory: mean {ratio.mean():.3f}, min {ratio.min():.3f}, max {ratio.max():.3f}")
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
    top.loglog(n, rp.iso8608_psd("B", n), "k", label="ISO 8608 class B")
    top.loglog(n, pxx, ".", label="Welch estimate")
    top.set_ylabel("G_d(n) [m³]")
    top.grid(True, which="both")
    top.legend()
    bottom.semilogx(n, ratio)
    bottom.set(xlabel="n [cycles/m]", ylabel="estimate / theory", ylim=(0.7, 1.3))
    bottom.grid(True, which="both")
    out_dir.mkdir(exist_ok=True)
    path = out_dir / "psd_comparison.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "results"
    print(f"Saved {main(out)}")