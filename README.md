# vd-road-scenarios

[![CI](https://github.com/RobCut/vd-road-scenarios/actions/workflows/ci.yml/badge.svg)](https://github.com/RobCut/vd-road-scenarios/actions/workflows/ci.yml)

`roadprofile`: a Python package for generating synthetic road profiles: ISO 8608 roughness, proving-ground surfaces, deterministic events, and a composer for multi-zone scenarios.

## Problem

Vehicle dynamics and durability simulations need road inputs. ISO 8608 defines a spectral model for stochastic roughness, but real proving grounds also contain deterministic events (bumps, potholes, steps) and narrow-band surfaces (Belgian block, cobblestone, washboard). Re-implementing each of these patterns from scratch, in a consistent way, is time-consuming and error-prone.

`roadprofile` provides a unified catalog and a composer that assembles them into a single spatial profile.

## What it does

- `iso8608_psd`, `iso8608_profile`: ISO 8608 classes A–H, mean-zero stochastic roughness.
- `sine`, `washboard`, `chirp`, `multi_sine`: deterministic periodic and sweep patterns.
- `belgian_block`, `cobblestone`: narrow-band stochastic proving-ground surfaces.
- `bump`, `pothole`, `crest`, `valley`, `edge`, `step`, `kink`, `flat`: events, discontinuities, and constant surfaces.
- `compose`: assemble segments into a multi-zone scenario, with deterministic seed derivation for the stochastic patterns.

## Installation

```bash
conda env create -f environment.yml
conda activate roadprofile
```

or, in any Python >= 3.13 environment, `pip install -e ".[plot,dev]"`. The package itself needs only NumPy; Matplotlib and SciPy are used by the examples.

## Quick start

```python
import matplotlib.pyplot as plt
from roadprofile import Segment, compose

segments = [
    Segment(0, 100, "iso8608", ("B",)),
    Segment(100, 100.6, "bump", (0.05, 0.6, 0)),
]
p = compose(120, 0.01, segments, seed=42)
plt.plot(p.x, p.z)
plt.show()
```

`p.segments[0].seed_used` holds the seed of the ISO segment: passing `p.segments` back to `compose` replays the same profile.

Patterns can also be used on their own:

```python
import roadprofile as rp

p = rp.iso8608_profile(100, 0.05, "C", seed=1)   # length [m], dx [m], class
p = rp.sine(20, 0.01, 2.0, 0.02, phase=0.3)      # frequency [cycles/m], amplitude [m]
```

## Results

![Catalog overview](results/catalog_overview.png)

*The complete catalog of 15 patterns on a common spatial grid.*

![Scenario showcase](results/scenario_showcase.png)

*A 1000 m mixed scenario built with `compose`: ISO B, Belgian block, bump, cobblestone, pothole, ISO C, washboard, ISO D.*

![Event zoom](results/scenario_zoom.png)

*Bump and pothole. The step at 650.6 m is a segment boundary: `compose` does not blend transitions.*

![PSD validation](results/psd_comparison.png)

*Welch estimate (class B, 10 km profile, 200 m segments) against ISO 8608: mean ratio 1.00, range 0.89–1.10 between 0.03 and 2.5 cycles/m.*

![ISO 8608 classes](results/iso8608_classes.png)

*Classes A to D with the same seed.*

## Method

Each pattern returns a `Profile` with NumPy arrays `x` and `z` and the spacing `dx` (`x` starts at 0). Patterns take `(length, dx, ...)` as first two arguments and follow common conventions: spatial frequency in cycles/m for sinusoidal patterns, wavelength in m for paving patterns, Nyquist checks, and a keyword-only `seed` for stochastic patterns. Errors derive from `RoadProfileError` and carry a `code` such as `roadprofile:invalidFrequency`.

`compose` snaps segment boundaries to the nearest sample, sums overlapping contributions, fills gaps with zero, and derives a distinct seed for every stochastic segment. The design decisions are documented in `docs/DESIGN.md`.

## Limitations

- 1D only: `z(x)`, no 3D surfaces or lateral variation (2D road patches are deferred).
- No vehicle model: this package produces road profiles, not vehicle responses. Simulation is out of scope.
- `compose` does not smooth transitions: if a stochastic segment ends at a non-zero elevation and the next starts at zero, the profile has a step. This is a deliberate choice, documented in DESIGN §13.
- No import from CRG/CSV yet (planned).
- ISO 8608 synthesis is limited to 0.011–2.83 cycles/m by default (configurable with `n_min`, `n_max`).
- Paving surfaces are illustrative models, not validated against measurements.
- Seeds are not portable between versions or languages: NumPy and MATLAB generators differ, so the same seed gives a different realization than the MATLAB version.

## Reproducibility

```bash
conda env create -f environment.yml
conda activate roadprofile
pytest
python examples/catalog_overview.py        # also: iso8608_classes, psd_comparison, scenario_showcase
```

Each script writes its figures to `results/`.

The tests compare the Python code with a reference produced by the original MATLAB implementation (MATLAB R2026b, v0.1.0): `tests/reference/matlab_reference.json`. MATLAB is not needed to run them. The reference stores the uniform random numbers used by the stochastic patterns, so the same spectra are reproduced exactly even though the generators differ. The original MATLAB code is kept in the `matlab-legacy` branch and in the tag `v0.1.0`.

## Documentation

- `docs/DESIGN.md`: design decisions, pattern conventions, seed handling.
- `DATA.md`: sources and notes on the formulas.

## License

MIT. See `LICENSE`.