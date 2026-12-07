"""Plot every pattern of the catalog on a common grid -> results/catalog_overview.png."""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import roadprofile as rp


def main(out_dir: Path) -> Path:
    length, dx = 20, 0.01
    patterns = {
        "sine": rp.sine(length, dx, 2.0, 0.02),
        "iso8608 class B": rp.iso8608_profile(length, dx, "B", seed=1),
        "washboard": rp.washboard(length, dx, 0.02, 0.5),
        "belgian_block": rp.belgian_block(length, dx, 0.008, 0.2, seed=1),
        "cobblestone": rp.cobblestone(length, dx, 0.005, 0.1, seed=1),
        "bump": rp.bump(length, dx, 0.10, 0.6, 10),
        "pothole": rp.pothole(length, dx, 0.05, 0.6, 10),
        "crest": rp.crest(length, dx, 0.05, 0.6, 10),
        "valley": rp.valley(length, dx, 0.05, 0.6, 10),
        "edge": rp.edge(length, dx, 0.05, 8, 12),
        "step": rp.step(length, dx, 0.05, 10),
        "kink": rp.kink(length, dx, 10, 0.01, -0.01),
        "chirp": rp.chirp(length, dx, 0.5, 5.0, 0.01),
        "multi_sine": rp.multi_sine(length, dx, [1, 2.5, 4], [0.01, 0.005, 0.002]),
        "flat": rp.flat(length, dx),
    }
    n_cols = 3
    n_rows = -(-len(patterns) // n_cols)
    fig, axes = plt.subplots(n_rows, n_cols, figsize=(14, 10), sharex=True, sharey=True)
    for ax, (name, p) in zip(axes.flat, patterns.items()):
        ax.plot(p.x, p.z, linewidth=1)
        ax.set_title(name)
        ax.grid(True)
        ax.set_ylim(-0.12, 0.12)
    for ax in axes[:, 0]:
        ax.set_ylabel("z [m]")
    for ax in axes[-1, :]:
        ax.set_xlabel("x [m]")
    fig.tight_layout()
    out_dir.mkdir(exist_ok=True)
    path = out_dir / "catalog_overview.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "results"
    print(f"Saved {main(out)}")