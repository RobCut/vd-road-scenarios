"""ISO 8608 classes A to D with the same seed -> results/iso8608_classes.png."""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import roadprofile as rp


def main(out_dir: Path) -> Path:
    fig, ax = plt.subplots(figsize=(12, 6))
    for road_class in "ABCD":
        p = rp.iso8608_profile(100, 0.05, road_class, seed=1)
        ax.plot(p.x, p.z, label=road_class)
    ax.set(xlabel="x [m]", ylabel="z [m]", title="ISO 8608 profiles, classes A to D (same seed)")
    ax.grid(True)
    ax.legend(loc="best")
    out_dir.mkdir(exist_ok=True)
    path = out_dir / "iso8608_classes.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "results"
    print(f"Saved {main(out)}")