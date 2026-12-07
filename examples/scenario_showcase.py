"""A mixed 1000 m scenario built with compose -> results/scenario_showcase.png, scenario_zoom.png."""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from roadprofile import Segment, compose

LENGTH = 1000
SEGMENTS = [
    Segment(0, 250, "iso8608", ("B",)),
    Segment(250, 400, "belgian_block", (0.008, 0.20)),
    Segment(400, 450, "flat"),
    Segment(450, 450.6, "bump", (0.10, 0.6, 0)),
    Segment(450.6, 600, "flat"),
    Segment(600, 650, "cobblestone", (0.005, 0.10)),
    Segment(650, 650.6, "pothole", (0.06, 0.6, 0)),
    Segment(650.6, 850, "iso8608", ("C",)),
    Segment(850, 900, "washboard", (0.02, 0.5)),
    Segment(900, 1000, "iso8608", ("D",)),
]


def main(out_dir: Path) -> tuple[Path, Path]:
    out_dir.mkdir(exist_ok=True)

    p = compose(LENGTH, 0.02, SEGMENTS, seed=42)  # coarse grid: readable at page width
    fig, ax = plt.subplots(figsize=(15, 4.5))
    ax.plot(p.x, p.z, linewidth=0.6)
    ax.set(xlabel="x [m]", ylabel="z [m]", title="Composed scenario (overview, dx = 0.02 m)")
    ax.grid(True)
    fig.tight_layout()
    overview = out_dir / "scenario_showcase.png"
    fig.savefig(overview, dpi=150)
    plt.close(fig)

    fine = compose(LENGTH, 0.005, SEGMENTS, seed=42)  # fine grid for the two events
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    for ax, (window, name) in zip(axes, [((449, 452), "Bump at 450 m"), ((648, 653), "Pothole at 650 m")]):
        ax.plot(fine.x, fine.z, linewidth=1.2)
        ax.set(xlim=window, xlabel="x [m]", ylabel="z [m]", title=name)
        ax.grid(True)
    fig.tight_layout()
    zoom = out_dir / "scenario_zoom.png"
    fig.savefig(zoom, dpi=150)
    plt.close(fig)
    return overview, zoom


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "results"
    for path in main(out):
        print(f"Saved {path}")