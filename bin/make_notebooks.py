#!/usr/bin/env python
""" Build the notebooks in notebooks/ from a single source of truth.

The notebooks import victor_class.kd and victor_class.kd_plots rather than
re-implementing anything, so they cannot drift away from the report. Run:

    conda run -n ocean14 python bin/make_notebooks.py
"""

import os

import nbformat as nbf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NB_DIR = os.path.join(ROOT, 'notebooks')

PREAMBLE = """\
import os, sys
sys.path.insert(0, os.path.abspath('..'))

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from victor_class import kd as K
from victor_class import kd_plots as P

P.style()
"""


def nb(cells):
    n = nbf.v4.new_notebook()
    n['cells'] = cells
    n['metadata'] = {
        'kernelspec': {'display_name': 'ocean14', 'language': 'python',
                       'name': 'python3'},
        'language_info': {'name': 'python'},
    }
    return n


def md(text):
    return nbf.v4.new_markdown_cell(text)


def code(text):
    return nbf.v4.new_code_cell(text.rstrip())


# --------------------------------------------------------------------------
# 01 -- Data QC
# --------------------------------------------------------------------------
qc = nb([
    md("""\
# Station M (Manazuru) — data quality control

Three replicate CIOPS casts, Sagami Bay, 27 July 2026.

This notebook establishes what can and cannot be trusted in these files,
*before* any attenuation coefficient is computed. Its three conclusions feed
directly into `02_kd_analysis.ipynb`:

1. the top 5 m is contaminated by wave focusing and must be excluded;
2. each channel has a noise-floor depth beyond which its light is gone, and
   the floor behaves in two different ways depending on wavelength;
3. package tilt looks alarming but turns out not to matter.

Companion report: `reports/attenuation_coefficients_2026.md`"""),

    code(PREAMBLE),

    md("""\
## 1. Reading the files

Two traps, both handled inside `K.load_cast()`:

- The files are **latin-1**, not UTF-8 — the micro and degree signs in the
  unit strings raise a `UnicodeDecodeError` on a default read.
- **`DateTimeUTC` is unusable.** It is a 12-hour clock whose AM/PM marker was
  written in a non-ASCII locale and survives only as `??`. Parsed naively,
  casts 002 and 003 appear to run *backwards* through noon. All timing here
  comes from `GeneralExcelTime` (Excel serial day), which is monotonic."""),

    code("""\
files = K.cast_files()
for f in files:
    print(os.path.basename(f))

df = K.load_cast(files[0])
print(f'\\n{df.shape[0]} rows x {df.shape[1]} columns')
print('wavelengths (nm):', K.wavelengths(df))"""),

    md("""\
## 2. Cast inventory

Each file is a complete down-and-up profile. Only the down-cast is used."""),

    code("""\
rows = []
for f in files:
    d = K.load_cast(f)
    dn = K.downcast(d)
    rows.append(dict(
        cast=os.path.basename(f).split('_')[2],
        rows=len(d), downcast_rows=len(dn),
        start=d['DateTime'].iloc[0],
        duration_s=round(d['time_s'].iloc[-1] - d['time_s'].iloc[0]),
        max_depth_m=round(d['depth'].max(), 1),
        descent_m_s=round((dn['depth'].iloc[-1] - dn['depth'].iloc[0]) /
                          (dn['time_s'].iloc[-1] - dn['time_s'].iloc[0]), 2),
        sample_ms=round(d['time_s'].diff().median() * 1000)))
pd.DataFrame(rows)"""),

    md("""\
## 3. The near-surface layer

Kd in the top few metres comes out ~3.5x its mid-column value. The scatter
below shows why that is not a property of the water: sample-to-sample
variability in EdZ/Ed0 is roughly four times larger in the top few metres than
anywhere below, which is what surface-wave focusing looks like.

This is the evidence for excluding the top `K.SURFACE_EXCLUDE` m from every
fit — and the reason these results say nothing about the near-surface layer."""),

    code("""\
d = K.downcast(K.load_cast(files[0]))
ratio = K.channel(d, 'EdZ', 490) / K.channel(d, 'Ed0', 490)

rows = []
for z0, z1 in [(2, 4), (4, 6), (8, 10), (18, 20), (28, 30)]:
    m = (d['depth'] >= z0) & (d['depth'] < z1)
    r = ratio[m]
    rows.append(dict(layer=f'{z0}-{z1} m', n=int(m.sum()),
                     mean=round(r.mean(), 4),
                     CV_pct=round(100 * r.std() / r.mean(), 1)))
print('Scatter of EdZ(490)/Ed0(490), cast 001')
pd.DataFrame(rows)"""),

    md("""\
## 4. The noise floor — two different behaviours

This is the subtle one, and getting it wrong silently corrupts the red
channels.

- **490 nm** never reaches its floor inside the cast.
- **665 nm** decays cleanly, then **plateaus at a small positive value**
  (~1e-3 µW cm⁻² nm⁻¹) below ~22 m. It never goes negative, so a test based on
  negative values is blind to it.
- **780 nm** has a floor centred on zero, so EdZ starts going negative.

A cutoff that only looked for negative values would miss the 665 nm plateau
and fit straight through it, returning a Kd *below the absorption of pure
water* — physically impossible. `K.noise_cutoff()` therefore tests **decay
rather than level**, including a bound at a_w(λ)."""),

    code("P.fig_qc_floor(K.run());"),

    code("""\
cut = {}
for f in files:
    d = K.downcast(K.load_cast(f))
    name = os.path.basename(f).split('_')[2]
    cut[name] = {wv: K.noise_cutoff(d, wv) for wv in K.wavelengths(d)}
print('Per-channel noise-floor cutoff depth (m)')
pd.DataFrame(cut)"""),

    md("""\
## 5. Tilt

Combined EdZ roll/pitch exceeds the strict 5° screen on most of the down-cast,
but exceeds 10° on only a few percent. Crucially, the high-tilt samples sit
almost entirely at the **bottom** of each cast, where the package decelerates
and is recovered — below the fit window for most channels.

Tilt is flagged at 10° rather than deleted, and it changes Kd by <0.7%."""),

    code("P.fig_qc_tilt(K.run());"),

    code("""\
rows = []
for f in files:
    d = K.downcast(K.load_cast(f))
    hi = d[d['tilt'] > K.TILT_FLAG]
    rows.append(dict(cast=os.path.basename(f).split('_')[2],
                     pct_over_5=round(100 * (d['tilt'] > 5).mean(), 1),
                     pct_over_10=round(100 * (d['tilt'] > 10).mean(), 1),
                     median_depth_of_high_tilt=round(hi['depth'].median(), 1)
                     if len(hi) else None))
pd.DataFrame(rows)"""),

    md("""\
## Conclusions carried into the Kd analysis

| Finding | Consequence |
|---|---|
| Top 5 m scatter is ~4x larger | exclude 0–5 m from all fits |
| Two distinct noise-floor behaviours | cutoff must test decay, not level |
| High tilt is confined to the cast bottom | 10° flag; effect on Kd <0.7% |
| Negative EdZ is the floor, not a bug | retain; do not clip |"""),
])


# --------------------------------------------------------------------------
# 02 -- Kd analysis
# --------------------------------------------------------------------------
kd = nb([
    md("""\
# Station M (Manazuru) — diffuse attenuation coefficients

Kd(z, λ) from three replicate CIOPS casts, Sagami Bay, 27 July 2026.
Quality control behind these choices is in `01_data_qc.ipynb`.

Kd is the negative slope of the Ed0-normalized log profile,

$$\\frac{E_d(z)}{E_d(0^+)} = C\\,e^{-K_d z}
  \\quad\\Longrightarrow\\quad
  \\ln\\!\\left(\\frac{E_{dZ}}{E_{d0}}\\right) = -K_d z + \\ln C$$

Normalizing by the deck reference matters here: Ed0(490) fell from 157 to 124
over the eight minutes spanned by the three casts, so without it that drift
would be read as a change in the water."""),

    code(PREAMBLE + "\nres = K.run()\nres['spectrum'].shape"),

    md("""\
## 1. The profiles being fitted

Shaded band is the excluded surface layer; dotted line is each channel's
noise-floor cutoff. Everything between them is what the fit sees."""),

    code("P.fig_profiles(res);"),

    md("""\
## 2. Depth-resolved Kd(z) — the primary product

A single Kd per cast would be misleading here. Kd falls by a factor of ~2.5
from the 5–10 m bin to a minimum at 20–25 m, then rises again below 25 m.

Note that the *relative* structure is strongest in the blue: Kd(490) varies by
a factor of 2.5 across the profile while Kd(555) varies by only 1.6. That
points to a depth-varying CDOM / phytoplankton contribution rather than a
change in the water itself."""),

    code("P.fig_kd_profile(res);"),

    code("""\
prof = res['profile']
tab = prof[prof.wavelength.isin(P.SHOWCASE)].pivot_table(
    index='z_mid', columns='wavelength', values='kd')
tab.index = [f'{z-2.5:.0f}-{z+2.5:.0f} m' for z in tab.index]
tab.round(3)"""),

    md("""\
## 3. The spectrum, and the physical floor

The dashed line is the absorption coefficient of pure water. Because

$$K_d = \\frac{a + b_b}{\\mu_d} \\;\\ge\\; a \\;\\ge\\; a_w$$

any retrieval falling **below** it is not measuring light — it is measuring the
instrument noise floor. That test is what disqualifies 710, 780 and 875 nm,
and it is also what caught an earlier bug in the cutoff logic that had returned
an impossible Kd(665) = 0.28 m⁻¹."""),

    code("P.fig_kd_spectrum(res);"),

    code("""\
s = res['spectrum'].sort_values('wavelength').copy()
s['Kd_over_aw'] = (s['kd'] / s['a_water']).round(2)
s[['wavelength', 'kd', 'sd_rep', 'cv_rep', 'z_bot', 'kd_common',
   'a_water', 'Kd_over_aw', 'retrievable']].round(4).to_string(index=False)
print(s[['wavelength', 'kd', 'sd_rep', 'cv_rep', 'z_bot', 'kd_common',
         'a_water', 'Kd_over_aw', 'retrievable']].round(4).to_string(index=False))"""),

    md("""\
### Why there are two Kd columns

The per-channel cutoffs differ — 16 m at 320 nm, 35 m at 490 nm — so `kd`
averages *different depth ranges at different wavelengths*. Since Kd falls with
depth, that alone biases the deep-fitting channels low. `kd_common` refits
everything over a single 5–15 m layer and is the column to use for spectral
shape or cross-instrument comparison.

The difference is not cosmetic: Kd(490) is 0.095 m⁻¹ over 5–35 m but
0.121 m⁻¹ over 5–15 m."""),

    code("""\
ok = res['spectrum'][res['spectrum'].retrievable]
kd490 = float(ok.loc[ok.wavelength == 490, 'kd'].iloc[0])
sd490 = float(ok.loc[ok.wavelength == 490, 'sd_rep'].iloc[0])
print(f'Kd(490)          = {kd490:.4f} +/- {sd490:.4f} 1/m')
print(f'1st optical depth = {1/kd490:.1f} m')
print(f'euphotic depth    = {4.6/kd490:.0f} m   '
      f'(casts reached only 32-38 m, so this is an extrapolation)')
print(f'retrievable channels: {int(ok.shape[0])} of {res[\"spectrum\"].shape[0]}')"""),

    md("""\
## 4. Repeatability — good, but not random

Replicate scatter is 0.8–2.7% across the visible. But cast 001 sits below the
mean at nearly every wavelength, 002 near it, and 003 above: a monotonic drift
over eight minutes, in the same direction as the falling Ed0.

The likely cause is that Ed0 normalization corrects the *amount* of incident
light but not its *angular distribution*. Increasing cloud makes the incident
field more diffuse, lengthening the mean photon path and genuinely raising Kd.

So `sd_rep` should be read as an **upper bound** on random error — part of it
is this systematic drift."""),

    code("P.fig_replicates(res);"),

    md("""\
## 5. Comparison with the published record at Station M

Station M (35°09′49″N, 139°10′33″E, bottom depth 120 m, off the Manazuru
Peninsula) is an established bio-optical time-series station. The published
work reports light penetration as **1% depths** rather than Kd, so the
comparison runs through $z_{1\\%} = \\ln(100)/K_d = 4.605/K_d$.

A 1% depth encodes the *column-average* Kd from the surface down; our fits
resolve Kd(z). Since Kd falls with depth here, our upper-layer values **should**
sit above the published column averages. The test is the sign and size of the
offset, not equality."""),

    code("""\
from victor_class import literature as L

tab, _ = L.comparison_table(res)
tab[['wavelength', 'lit_z1_m', 'lit_kd', 'lit_kd_lo', 'lit_kd_hi',
     'ours_kd', 'ours_layer_m', 'ratio', 'within_lit_range']].round(3)"""),

    code("P.fig_literature(res);"),

    md("""\
All three UV channels fall inside the published seasonal range, offset by
1.3–2.0x in the direction the depth structure predicts.

The euphotic depth is the sharper test — and it shows how much the answer
depends on *which* Kd you use when Kd varies by 2.5x over the profile."""),

    code("""\
eu, (zeu, zsd) = L.euphotic_comparison(res)
print(f'published euphotic depth: {zeu:.0f} +/- {zsd:.0f} m\\n')
eu.round(4)"""),

    md("""\
The deep-layer Kd(490) gives **59 m against a published 62 ± 15 m** — the
comparison that should be made, since the light field below 35 m is governed by
the deep Kd rather than the near-surface layer. Using the upper-layer value
instead would have given 38 m and the wrong conclusion that this was an
unusually turbid day.

The most useful agreement is qualitative, though: the published Station M work
reports **two distinct attenuation coefficients within a single water column**,
attributed to chlorophyll pigments plus dissolved organic material in the upper
layer. That is an independent observation of the structure found here, and it
supports the CDOM interpretation — the effect is strongest in the blue, where
CDOM absorption climbs steeply."""),

    md("""\
## Summary

- **Kd(490) = 0.095 ± 0.002 m⁻¹**; attenuation minimum at 490 nm; moderately
  clear coastal water.
- **Kd(z) is the meaningful product** — it varies by a factor of 2.5 over the
  profile, so any single number describes no part of it well.
- **16 of 19 channels are retrievable.** 710, 780 and 875 nm are not, and no
  reprocessing will recover them.
- **The results agree with the published record at Station M** — all three UV
  channels inside the published seasonal range, and a deep-layer euphotic depth
  of 59 m against a published 62 ± 15 m.
- **The most valuable addition to the next deployment is a dark cast**: it
  would let the floor be subtracted rather than avoided, extending every
  channel's usable depth range and settling whether the Kd upturn below 25 m
  is real."""),
])


RRS_PREAMBLE = PREAMBLE + """
from victor_class import rrs as R
from victor_class import rrs_plots as RP
"""


# --------------------------------------------------------------------------
# 03 -- Rrs method and its dominant uncertainty
# --------------------------------------------------------------------------
rrs_method = nb([
    md("""\
# Station M (Manazuru) — R$_{rs}$ method and uncertainty

Remote-sensing reflectance is the water-leaving radiance normalized by the
incident irradiance:

$$R_{rs}(\\lambda) = \\frac{L_w(0^+)}{E_d(0^+)} = 0.54\\,
  \\frac{L_u(0^-)}{E_{d0}}$$

The catch is that $L_u(0^-)$ is **not measured**. It has to be extrapolated
upward from the LuZ profile, and this notebook is about how much that choice
costs — because it costs more than everything else combined.

Results are in `04_rrs_results.ipynb`; the report is `reports/rrs_2026.md`."""),

    code(RRS_PREAMBLE),

    md("""\
## 1. What the fit sees

The shaded band is the fit layer; the dotted line is the fitted exponential
extended to the surface; the filled circle is $L_u(0^-)$."""),

    code("RP.fig_lu_profiles();"),

    md("""\
## 2. The dominant uncertainty

$K_{Lu}$ varies with depth just as $K_d$ does, so the fitted intercept depends
on which layer is used — and fitting deeper systematically **underestimates**
$L_u(0^-)$, because the profile is steepest near the surface."""),

    code("""\
sens = R.layer_sensitivity()
order = [f'{a}-{b} m' for a, b in R.SENSITIVITY_LAYERS]
sens[sens.wavelength.isin([443, 490, 555])].pivot_table(
    index='layer', columns='wavelength', values='rrs').reindex(order).round(5)"""),

    code("RP.fig_layer_sensitivity();"),

    md("""\
This is awkward: the Kd analysis excluded the top 5 m as
wave-focusing-contaminated, and R$_{rs}$ needs precisely that layer. A 5–15 m
fit would be consistent with the Kd processing but would report R$_{rs}$
67–78% too low — and R$_{rs}$(490) = 0.001 sr⁻¹ is implausibly low for coastal
water, where 0.003 is typical.

**The reassuring result is that the answer converges.** Going from 3–10 m to
2–8 m changes R$_{rs}$(490) by 29%; going from 2–8 m to 2–6 m changes it by
only 1%. The shallow limit is a plateau, not a runaway — which is what should
happen if the fit is approaching the true surface value rather than chasing
noise."""),

    code("""\
for wv in (443, 490, 555):
    s = sens[sens.wavelength == wv].set_index('layer')['rrs']
    print(f'{wv} nm: 3-10 -> 2-8 m: {100*(s["2-8 m"]/s["3-10 m"]-1):+6.1f}%   '
          f'2-8 -> 2-6 m: {100*(s["2-6 m"]/s["2-8 m"]-1):+6.1f}%')"""),

    md("""\
## 3. Inelastic sources, and why fitting shallow helps twice

$K_{Lu}$ and $K_d$ should be broadly similar. Comparing them **over matched
depth layers** shows they are — except in the red, and except at depth.

This diagnostic is easy to get wrong: comparing $K_{Lu}$ from a shallow layer
against $K_d$ from a deeper one produces a ratio driven by the $K_d(z)$
gradient rather than by anything about the light field, and would invent an
inelastic signal where there is none. Both must be fitted over the same
layer."""),

    code("""\
shallow = R.klu_vs_kd(R.FIT_TOP, R.FIT_BOT).set_index('wavelength')
deep = R.klu_vs_kd(5, 15).set_index('wavelength')
pd.DataFrame({'KLu/Kd 2-8 m': shallow['ratio'],
              'KLu/Kd 5-15 m': deep['ratio']}).round(2)"""),

    code("RP.fig_klu_kd();"),

    md("""\
Upwelling radiance decaying at **half** the rate of downwelling irradiance is
not possible for elastically scattered light. It is the signature of Raman
scattering and chlorophyll fluorescence generating light *in situ*: as the
elastic red signal is extinguished, the inelastic contribution — fed by the
still-abundant blue-green light — dominates what the radiance sensor sees, and
the profile flattens.

The contribution is modest in the 2–8 m fit layer (0.86–0.94) and severe below
it. So fitting shallow is favoured for a second, independent reason."""),

    md("""\
## 4. Corrections not applied

**Self-shading** needs the LuZ collector radius, which is not in the file
header. With an assumed 5 cm radius and $K_d$ as an upper bound on absorption,
the error is ~1% in the blue-green and ~5% in the red. R$_{rs}$ is biased
*low* by self-shading, so these are one-sided.

**BRDF / f–Q** has not been applied: R$_{rs}$ here is for the actual
illumination and viewing geometry. It would matter for a satellite match-up,
but not for comparing three casts taken eight minutes apart."""),

    code("R.self_shading_scale()[lambda d: d.wavelength.isin([443, 490, 555, 665])].round(3)"),
])


# --------------------------------------------------------------------------
# 04 -- Rrs results
# --------------------------------------------------------------------------
rrs_results = nb([
    md("""\
# Station M (Manazuru) — R$_{rs}$ results

Remote-sensing reflectance from three replicate CIOPS casts, 27 July 2026,
extrapolated from a 2–8 m fit layer. Method and uncertainty:
`03_rrs_method.ipynb`. Report: `reports/rrs_2026.md`."""),

    code(RRS_PREAMBLE + "\nres = R.run()\nspec = res['spectrum']"),

    code("RP.fig_rrs_spectrum(res);"),

    code("""\
spec[['wavelength', 'rrs', 'sd_rep', 'cv_rep', 'klu', 'rel_se',
      'red_caveat', 'usable']].round(5)"""),

    md("""\
## The spectrum is green-peaked

R$_{rs}$ rises monotonically from a local minimum at 443 nm to **0.0066 sr⁻¹
at 565 nm** — the classic shape of productive or CDOM-rich coastal water, where
absorption by phytoplankton and coloured dissolved organic matter suppresses
blue reflectance. It agrees with the Kd analysis at this station, which found
the steepest depth gradient and the strongest CDOM-like signature in the blue.

Note a limitation of the channel set: R$_{rs}$ is **still rising** at 565 nm,
the longest wavelength in the clean group, and the next channel (625 nm)
already carries the red caveat. The true peak may lie beyond 565 nm and is not
resolved here."""),

    code("""\
good = spec[spec.usable & ~spec.red_caveat]
peak = good.loc[good['rrs'].idxmax()]
print(f'peak: {int(peak.wavelength)} nm, Rrs = {peak.rrs:.5f} 1/sr')
print(f'blue/green ratio Rrs(443)/Rrs(555) = '
      f'{float(good.set_index("wavelength").loc[443, "rrs"]) /
         float(good.set_index("wavelength").loc[555, "rrs"]):.3f}')
print(f'replicate CV range: {good.cv_rep.min():.1f}-{good.cv_rep.max():.1f}%')"""),

    md("""\
## Chlorophyll fluorescence at 683 nm

Pure water absorbs most strongly around 670–680 nm, so R$_{rs}$ there should be
a local **minimum**. It is not — which means light is being generated in the
water column."""),

    code("""\
flh = R.fluorescence_line_height(spec)
for k, v in flh.items():
    print(f'{k:>10}: {v:.5f}')
print(f'\\nline height is {100*flh["flh"]/flh["baseline"]:.0f}% above baseline')"""),

    md("""\
A line height of 1.29×10⁻³ sr⁻¹, 168% above baseline, is a large and
unambiguous sun-induced chlorophyll fluorescence signal — and an independent
confirmation of the inelastic interpretation in `03_rrs_method.ipynb`.

Two cautions: it is not calibrated to a chlorophyll concentration (that needs
the fluorescence quantum yield and a water-absorption correction at the
baseline wavelengths), and 683 nm carries the largest fit standard error in the
set at 32%. It is a solid **detection**, a soft **quantity**."""),

    md("""\
## Summary

- R$_{rs}$ retrieved at 15 of 19 channels; green-peaked, **0.0066 sr⁻¹ at
  565 nm**, blue-depressed — productive coastal water.
- **Quote ~30% uncertainty, not the 7–11% replicate scatter.** The
  extrapolation choice dominates everything instrumental.
- **Clear chlorophyll fluorescence at 683 nm**, 168% above baseline.
- Inelastic sources contaminate the red at depth but only modestly in the
  2–8 m fit layer.
- The single most useful improvement to the next deployment would be
  **deliberate near-surface data between 0.5 and 2 m**, which would pin the
  extrapolation down directly instead of by a convergence argument."""),
])


def main():
    os.makedirs(NB_DIR, exist_ok=True)
    for name, notebook in [('01_data_qc', qc), ('02_kd_analysis', kd),
                           ('03_rrs_method', rrs_method),
                           ('04_rrs_results', rrs_results)]:
        path = os.path.join(NB_DIR, f'{name}.ipynb')
        nbf.write(notebook, path)
        print(f'wrote {os.path.relpath(path, ROOT)}')


if __name__ == '__main__':
    main()
