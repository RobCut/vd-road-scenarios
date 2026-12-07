# Design Decisions

## 1. Frequency band

`iso8608_profile` synthesises the lines n = k/Leff inside [`n_min`, `n_max`],
by default 0.011–2.83 cycles/m, always below Nyquist. DC and the Nyquist
line are excluded. `n_min=0, n_max=math.inf` gives the full spectrum. A band
without any line raises `EmptyBandError`.

## 2. Amplitude scaling

The PSD is single-sided. Each bin carries variance `G*Δn`, corresponding
to a cosine of amplitude `A = √(2·G·Δn)`. With the Hermitian pair and
`z = irfft(X)·N`, the relation is `|X| = √(G·Δn/2)`. The variance of
the generated profile is `mean(z**2) = Σ G·Δn`.

## 3. Generation method

Amplitudes are fixed by the ISO 8608 model, phases are drawn from a
uniform distribution in `[0, 1)` (times 2π). Consequences:

- The periodogram of any single realization matches the theoretical PSD
  exactly by construction.
- Profiles of different classes with the same seed are exact scaled
  copies (factor 2 per class), because only the amplitudes change.
- A single point of the ensemble is not exactly Gaussian: the excess
  kurtosis is -1.5·Σσk⁴/(Σσk²)², with σk² the variance of line k. With
  the default band it is about -0.60 (L = 80 m), -0.30 (L = 100 m) and
  -0.05 (L = 1000 m), as the first line carries 61%, 39% and 9% of the
  variance. Use long profiles if Gaussianity matters.

`examples/psd_comparison.py` checks the spectrum independently of the
generator's frequency grid, with a Welch estimate (`scipy.signal.welch`,
Hann window, 50% overlap) on a 10 km profile.

## 4. Length and spacing

`N = round(L/dx)`, with halves rounded up like MATLAB (`floor(x + 0.5)`),
not Python's banker's rounding. The effective length is `Leff = N*dx`, which
may differ from the requested `L`. The spectral resolution is `Δn = 1/Leff`.
Spectral generators need `N >= 4`, other patterns `N >= 2`
(`InvalidLengthError`). Narrow-band surfaces also need a road at
least `wavelength/bandwidth` long.

## 5. Seed handling

Stochastic patterns take a keyword-only `seed` (a non-negative integer, not a
bool). Each call creates its own `numpy.random.Generator`, so the global NumPy
state is never touched and a given seed always gives the same profile. Without
a seed, a fresh entropy source is used and every call gives a different
realization. Seeds reproduce results within this package, not across languages
or across NumPy generator changes; the MATLAB comparison tests therefore use
the stored uniform random numbers, not seeds.

## 6. Common profile structure

Every pattern returns a frozen `Profile` dataclass with fields:

- `x`: NumPy array of positions (m), starting at 0
- `z`: NumPy array of road height (m), same length as `x`
- `dx`: spatial resolution (m)

`N = round(L/dx)` and `x[-1] = (N-1)*dx`. This convention is shared by all
patterns, including compose, which returns a `Composition` (a `Profile` with
the extra field `segments`).

Function signatures follow `pattern(length, dx, <parameters>, *, option=...)`,
with `length` and `dx` first because they define the domain. Options that are
common to many patterns are keyword-only with sensible defaults (e.g.
`phase=0`). Names are snake_case: `multi_sine`, `belgian_block`.

Errors derive from `RoadProfileError`; each subclass has a `code` equal to the
original MATLAB identifier (`roadprofile:invalidWidth`, ...).

## 7. Frequency vs wavelength

`sine`, `chirp` and `multi_sine` take spatial frequency (cycles/m), as in
ISO 8608. `washboard`, `belgian_block` and `cobblestone` take wavelength
(m), the natural description of a paved surface.

## 8. Nyquist and aliasing

`sine`, `chirp`, `multi_sine` (and `washboard`, through `sine`) reject
frequencies at or above `1/(2*dx)`. Narrow-band surfaces require
`n0 + 3*sigma <= 1/(2*dx)`. Both raise `InvalidFrequencyError`.

## 9. Mean behavior

Spectral generators (`iso8608_profile`, `belgian_block`, `cobblestone`)
are mean-zero. Deterministic patterns keep their natural mean.

## 10. Bump pattern

The `bump` pattern produces a single isolated obstacle with a versine
(raised-cosine) profile:

    z(x) = amplitude/2 * (1 - cos(2*pi*(x - position)/width))  for position < x <= position + width

Parameters:

- `amplitude` is the peak height, reached at the midpoint `position + width/2`.
  Not peak-to-peak.
- `width` is the base width, the length of the window where the bump is
  non-zero.
- `position` is the start position; the bump extends to `position + width`.

Design choices:

- **Shape**: versine, not half-sine. The versine has zero slope at the
  edges, so the profile is C1 continuous. A half-sine would have
  non-zero end slopes, which is standard for regulation-defined speed
  bumps but more demanding on numerical solvers. This is a deliberate
  choice in favour of C1 continuity.
- **Width minimum**: `width >= 4*dx`. Below this threshold the window
  contains at most four samples and the shape is degenerate; the
  function raises `InvalidWidthError`. Note that 4*dx does not
  guarantee a well-sampled peak: if `position` is not aligned with the grid,
  the highest sample can be up to 15% below `amplitude` (worst case with
  `width = 4*dx` and offset `dx/2`). The peak sampling error drops below
  1% for `width >= 16*dx`.
- **Overlap with road**: the bump window must overlap
  `[0, (N-1)*dx]` with non-zero length. Mere touching at a single
  point (e.g. `position + width == 0` or `position == (N-1)*dx`) is treated as no
  overlap and raises `InvalidPositionError`. Partial overlap
  (bump starting before 0 or extending past the last sample) is
  allowed and the bump is truncated to the road domain. Silent
  all-zero profiles are considered user errors and are not accepted.
- **Potholes**: `pothole(length, dx, depth, width, position)` negates the
  `z` field of `bump(length, dx, depth, width, position)`. `x` and `dx` are unchanged.
  `bump` itself accepts only non-negative amplitude; the sign
  convention is captured by the function name, not by the amplitude.

## 11. Pothole pattern

`pothole` is the negation of `bump` on the `z` field, with `depth >= 0`. The
parameter name is `depth` (not `amplitude`) because the sign is captured by the
function name, not by the value. All validity constraints of `bump` apply
unchanged: width minimum `width >= 4*dx`, overlap requirement, `N >= 2`,
finiteness and non-negativity of the amplitude.

This relationship means that any future fix or refinement to `bump`
(for example a change in the width minimum or the shape) propagates
automatically to `pothole`. The same holds for `valley` and `crest`.

## 12. Flat pattern

`flat(length, dx, height=0.0)` produces a constant road elevation:

    z(x) = height     for all x in [0, (N-1)*dx]

Default `height = 0` makes it a gap filler in composed scenarios: any
region not covered by an explicit segment is flat at zero elevation.
Non-zero `height` produces a raised or lowered constant surface, useful
for testing discontinuities and step responses.

`flat` does not smooth transitions. A non-zero height at the boundary
between two segments produces a step in the profile. This is a
deliberate choice: smoothing would hide a discontinuity from the user,
whereas for robustness testing the user may want to inject one
explicitly. The v0.1 scope deliberately omits fade/transition regions
in `compose`; a future release may add them as an optional feature.

## 13. Compose

`compose(length, dx, segments, *, remove_mean=False, seed=None)` assembles a
composite profile from a sequence of `Segment(start, stop, type, params,
options, seed_used)` objects. `params` are the positional arguments passed to
the pattern after `(segment_length, dx)`, `options` the keyword ones.

**Tiling on indices.** Segment boundaries are snapped to the nearest
sample:

    i0 = round(start / dx)
    i1 = round(stop / dx)

and the segment covers samples `i0 : i1` (zero-based, stop excluded). Its local
length is `(i1 - i0) * dx`, which is exactly the length passed
to the pattern. Consequence: two contiguous segments `[a, b)` and
`[b, c)` tile without gaps or overlaps, regardless of `a, b, c` being
multiples of `dx`.

**Validation.** Each segment is checked for `start` and `stop` being finite
real numbers. A segment with `i0 < 0`, `i1 > N`, or `i0 >= i1` raises
`InvalidSegmentError`. A `type` not in the allowed set (`sine`, `washboard`,
`chirp`, `multi_sine`, `bump`, `pothole`, `crest`, `valley`, `edge`, `step`,
`kink`, `flat`, `iso8608`, `belgian_block`, `cobblestone`) raises
`UnknownPatternError`. Pattern-level errors (for example `InvalidWidthError`
from a bump whose segment is too short) and wrong arguments are wrapped as
`InvalidSegmentError` with the segment index in the message and the original
exception as `__cause__`.

**Overlap and gaps.** Overlapping segments are summed where they
overlap. Regions not covered by any segment remain at zero elevation
(equivalent to `flat(length, dx)`).

**Relative positions.** Parameters in `params` are passed positionally
to the pattern after `(segment_length, dx)`. The `position` argument of `bump`
and `pothole` is therefore relative to the start of the segment, not to
the global `x`. A bump with `start = 50, position = 0` peaks at
`x = 50 + width/2`.

**Seed derivation.** Every stochastic segment (`iso8608`, `belgian_block`,
`cobblestone`) gets a seed in `[1, 2**31 - 1]`, drawn from a
`numpy.random.default_rng(seed)` created by `compose` (fresh entropy if no
`seed` is given). The value is stored in the `seed_used` field of the segments
of the returned `Composition`. A non-`None` `seed_used` in the input takes
precedence, so `compose(length, dx, p.segments)` replays the composition. The
number is drawn even when `seed_used` is given, so the seeds of the following
segments do not change. A `seed` inside `options` is rejected.

**Independent realizations.** Each `iso8608` segment is an independent
realization: it has no content below `max(n_min, 1/segment_length)`, and it is
mean-zero on its own domain. Two 100 m B segments are therefore *not* equivalent
to one 200 m B profile: the low-frequency content differs, and the mean
of each segment is removed separately before being composed.

**Discontinuities.** `compose` does not smooth transitions. If a
stochastic segment ends at a non-zero elevation and the next starts at zero,
the profile has a step at the boundary. This is a deliberate design choice,
consistent with `flat` (see §12). Smoothing will be added as an optional
feature in a future release if needed.

**Empty segments.** An empty sequence is valid and produces a flat zero profile.

## 14. Stochastic patterns and reproducibility

Three patterns are stochastic: `iso8608_profile`, `belgian_block`,
`cobblestone`. Each accepts an optional keyword-only `seed` (see §5).

**Reproducibility.** `compose` derives a distinct seed for every
stochastic segment, whether or not a global `seed` is given. The
derived seed is stored in `seed_used`, so each segment can be regenerated
individually with `pattern(segment_length, dx, ..., seed=seed_used)`. To replay
a composition, pass `p.segments` back or use the same global `seed`.

**Direct use.** Patterns called directly with a fixed `seed` are
deterministic. Patterns called directly without a `seed` are not. There
is no auto-derivation at the pattern level: `compose` is the only
function that derives seeds automatically.

**Anti-aliasing.** Event patterns are sampled at `dx` without any anti-aliasing
filter. Rendering a long profile at page width compresses many samples into few
pixels and may look blocky. For readable figures, use `dx` comparable to
the smallest feature you want to show, or plot a zoom.

## 15. Other patterns

- `chirp`: linear frequency sweep from `f0` at x = 0 to `f1` at x = length.
- `multi_sine`: sum of sinusoids with independent amplitudes and phases.
- `belgian_block`, `cobblestone`: Gaussian PSD, relative bandwidth 0.30 and
  0.15; the input is the RMS height, and the output has exactly that RMS.
- `crest`, `valley`: triangular, non-negative height, width >= 4*dx.
- `edge`: plateau on [start, stop), 0 <= start < stop <= N*dx.
- `step`: sharp, or a logistic transition when `width > 0`. The logistic is
  evaluated through `tanh`, which gives the same values and does not overflow
  for very small widths.
- `kink`: slope change at a non-negative position, z(0) = 0.

## 16. Relation to the MATLAB version

The package is a port of the MATLAB toolbox (v0.1.0, kept in the
`matlab-legacy` branch). The numerical behaviour is the same, checked against
`tests/reference/matlab_reference.json` with tolerance 1e-12 on all
deterministic patterns and, for the stochastic ones, with the same phases.
Differences: snake_case names, keyword-only options (`phase`, `width`, `seed`),
`Profile` objects instead of structs, `Segment` objects instead of struct arrays,
and seeds that do not reproduce the MATLAB realizations.