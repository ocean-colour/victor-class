 # Analyze the three casts with the CIOPS

 ## Goals

 This file will analyze the attenuation coefficients from the three casts with the CIOPS and write a report named `reports/attenuation_coefficients_2026.md` and a set of Jupyter Notebooks in `notebooks/`.

 ## Context

You can find 3 casts with the CIOPS in the `data/` folder.  These are CSV files

See the `context.md` file for more information about the data.

See the scripts in `victor_class/explore_casts.py` 

## Prompts

### Kd

1. Read this file and read the context.  Your first task is to calculate the attenuation coefficients for Station M.  Ask me questions about this in the Q&A/Kd section below before proceeding.  Log your work in the Logs section below.

2. Read this file.  I have answered your questions.  Now, write a report named `reports/attenuation_coefficients_2026.md` that summarizes the results of the analysis.  Also create the Notebooks in `notebooks/` that summarize the results of the analysis.  Be sure to include illustrative figures in both. Log your work in the Logs section below.

3. Do a literature search for the attenuation coefficients for Station M.  Compare your results to the literature.  Update your report. Log your work in the Logs section below.

### Rrs

1. Read this file and read the context.  Your next task is to calculate the remote-sensing reflectance for Station M.  Ask me questions about this in the Q&A/Rrs section below before proceeding.  Log your work in the Logs section below.

2. Read this file.  I have answered your questions.  Now, write a report named `reports/rrs_2026.md` that summarizes the results of the analysis.  Also create the Notebooks in `notebooks/` that summarize the results of the analysis.  Be sure to include illustrative figures in both. Log your work in the Logs section below.

## Q&A

### Kd

Questions before computing Kd, 2026-07-27. Answers inline, please.

Context for several of these: I ran `victor_class/kd_structure.py` first,
because whether Kd is depth-dependent decides the method. It is, strongly and
consistently across all three casts. Kd(490) by depth window (1/m):

| window | c001 | c002 | c003 |
|--------|------|------|------|
| 0-5 m   | 0.280 | 0.269 | 0.295 |
| 5-10 m  | 0.176 | 0.198 | 0.213 |
| 10-15 m | 0.098 | 0.098 | 0.105 |
| 15-20 m | 0.082 | 0.090 | 0.089 |
| 20-25 m | 0.082 | 0.074 | 0.078 |
| 25-30 m | 0.101 | 0.100 | 0.096 |
| 30-40 m | 0.106 | 0.132 | 0.141 |

So Kd near the surface is ~3.5x its mid-column value, falls to a minimum near
15-25 m, then rises again below 25 m. The same shape appears at 443 and 555 nm.
A single log-linear fit over 5-25 m leaves systematic curvature in the
residuals (mean residual +0.025, -0.041, -0.024, +0.040 in successive 5 m
bins; RMS 8%), i.e. the one-layer model is demonstrably wrong for these data.

1. **Is "Station M" these three casts?** The task says Station M, but the
   files are named `SagamiBay_CAST_001/002/003` and carry no station name or
   position. My assumption is that all three casts are Station M and there is
   no other data. Correct? If Station M is something else, I am missing a file.
>A. Yes it is Station M as in Manazuru

2. **One Kd per cast, or a depth-resolved Kd(z)?** Given the structure above,
   a single number per cast would hide a real factor-of-3 gradient. I
   recommend reporting **both**: Kd(z, lambda) in depth bins as the primary
   product, plus a single layer-averaged Kd(lambda) for comparability with
   other work. Do you want both, and if a single value, over what layer?
>A. I want both, a depth-resolved Kd(z) and a single layer-averaged Kd(lambda).

3. **What is the elevated near-surface Kd?** The 0-5 m values are 3x the
   mid-column ones in every cast and channel. That can be real (a surface
   CDOM/phytoplankton layer, or the direct-to-diffuse transition of the light
   field) or artifact (wave focusing, ship shadow, self-shading, package
   trim). The sample-to-sample scatter supports at least some artifact:
   EdZ/Ed0 has CV 14.9% at 2-4 m against ~4% at 8-10 m. Do you want the top
   few metres (a) reported as-is, (b) excluded from the fit, or (c) reported
   but flagged? And do you have prior expectation for Sagami Bay here?
>A. Exclude it, but note this in the report

4. **Deep cutoff.** Kd turns upward again below 25 m. This may be a real
   deeper layer or the onset of the noise floor. I would set a
   per-wavelength deep limit at the depth where EdZ/Ed0 drops below some
   multiple of the noise floor, rather than using a fixed depth for all
   channels. Is a per-channel cutoff acceptable, or do you want one fixed
   depth range for every wavelength so the spectra are strictly comparable?
>A. A per-channel cutoff is acceptable

5. **Channel exclusions.** From the exploration, 320, 710, 780 and 875 nm are
   noise-floor dominated (replicate CV 10-26%, and NIR Kd fits come out at
   0.2-0.7 1/m where pure water alone demands ~2-3). I plan to compute them
   but mark them unreliable rather than silently dropping them. Agreed?
>A. Agreed, mark them as uncertain not unreliable

6. **Tilt threshold.** You said flag rather than delete. Combined EdZ
   roll/pitch exceeds 5 deg on 70-85% of down-cast rows but exceeds 10 deg on
   only 2-5%. I recommend **flag at 10 deg**, and report Kd with and without
   the flagged rows so the sensitivity is visible. OK?
>A. OK, flag at 10 deg

7. **How to combine the three replicates.** Two defensible routes: fit each
   cast then average the three Kd values (spread across casts becomes the
   error bar), or pool all three profiles and fit once (more samples, but
   hides cast-to-cast variability). I recommend **fit-then-average**, since
   you asked for a repeatability assessment. Preference?
>A. Fit-then-average

8. **Uncertainty.** I plan to quote both the fit standard error within a cast
   and the standard deviation across the three replicates, since they measure
   different things and the replicate spread was the larger of the two (~4%
   at 490 nm). Do you also want a bootstrap, or is that sufficient?
>A. That is sufficient, but comment on bootstrap as a potential improvement

9. **The monotonic cast-to-cast trend.** Kd rises 001 -> 002 -> 003 in nearly
   every visible channel while Ed0 falls. Should I treat this as a real
   signal worth investigating in the report (water mass, sun angle), or just
   note it and fold it into the replicate error bar?
>A. Note it and fold it into the replicate error bar

10. **Notebooks.** The goal names `notebooks/` (plural). I suggest two: one
    for data QC (tilt, noise floor, replicate agreement) and one for the Kd
    calculation and spectra. Does that split work, or do you want a
    different organization -- e.g. one notebook per cast?
>A. That split works.

### Rrs

Questions before computing Rrs, 2026-07-27. Answers inline, please.

I ran `victor_class/rrs_explore.py` first (diagnostic only, no products
written). One result dominates everything else and shapes most of what
follows.

**The extrapolation layer changes Rrs by a factor of four.** Rrs needs
Lu(0-), obtained by extrapolating the LuZ profile up to the surface:

    Rrs = Lw(0+) / Ed(0+) ~= 0.54 * Lu(0-) / Ed0

Because KLu varies with depth just as Kd does, the answer depends heavily on
which layer is fitted. Rrs (1/sr), 3-cast mean:

| fit layer | 443 nm | 490 nm | 555 nm | vs 2-8 m |
|---|---|---|---|---|
| 2-8 m   | 0.00178 | 0.00300 | 0.00616 | — |
| 3-10 m  | 0.00121 | 0.00235 | 0.00550 | -11 to -32% |
| 5-10 m  | 0.00075 | 0.00171 | 0.00437 | -29 to -58% |
| 5-15 m  | 0.00043 | 0.00101 | 0.00189 | -66 to -76% |
| 10-20 m | 0.00030 | 0.00077 | 0.00114 | -74 to -83% |

Fitting deeper systematically *underestimates* Lu(0-), because the profile is
steepest near the surface. The shallowest layers give the most plausible
values -- Rrs(490) ~ 0.003 1/sr is a normal coastal number, 0.001 is low -- but
they sit inside the top 5 m we excluded from the Kd analysis for wave
focusing. **Rrs needs precisely the layer the Kd work threw away.** There is no
way to avoid this; the questions below are about how to manage it.

1. **Which extrapolation layer, given the above?** My recommendation is to fit
   as shallow as the data allow -- **2-8 m** -- with tilt and outlier
   screening, and to report the layer-choice sensitivity as the dominant
   uncertainty rather than burying it. The alternative (fit 5-15 m for
   consistency with the Kd analysis) is self-consistent but biases Rrs low by
   ~70%, which I do not think is defensible. Do you agree, and how shallow are
   you willing to go?
>A. I agree, fit as shallow as the data allow -- 2-8 m

2. **Log-linear, or a curved fit?** A single exponential is the wrong model
   for the same reason it was wrong for Kd. Options: (a) log-linear over a
   shallow layer; (b) fit a quadratic in ln(Lu) vs z, which captures KLu(z)
   and extrapolates with the correct curvature; (c) take the shallowest
   reliable bin as Lu(0-) directly with no extrapolation. I lean to **(b)**,
   with (a) reported alongside as a check. Preference?
>A. Let's do (a)

3. **The red channels look inelastically sourced.** KLu/Kd is ~0.9-1.4 across
   the visible, as expected, but drops to **0.47-0.49 at 665, 670 and 683 nm**.
   Upwelling radiance decaying at half the rate of downwelling irradiance is
   the signature of Raman scattering and sun-induced chlorophyll fluorescence
   generating light in situ. If so, Lu in the red is not a simple exponential
   and extrapolating it is invalid. Do you want Rrs restricted to <600 nm, or
   computed in the red with an explicit caveat? (683 nm in particular could be
   interesting *as* a fluorescence signal rather than as Rrs.)
>A. Computed in the red with an explicit caveat

4. **Self-shading correction.** Gordon & Ding (1992) needs the radius of the
   LuZ head and the solar zenith angle. With an assumed radius of 5 cm the
   error is ~1-2% at 443-555 nm but ~5% at 665 nm, so it matters mainly in the
   red. **Do you know the actual LuZ collector radius?** Without it I would
   apply no correction and state the magnitude as an uncertainty.
>A. I do not know the actual LuZ collector radius, so apply no correction and state the magnitude as an uncertainty

5. **Interface factor.** I plan the standard flat-sea
   Lw(0+) = 0.54 x Lu(0-), i.e. (1-rho)/n^2 with rho = 0.021 and n = 1.34. Do
   you want the sea-state dependence explored, or is the constant fine?
>A. This is fine.  The waves were small

6. **Ed(0+).** I plan to use the Ed0 deck reference directly as the
   above-water downwelling irradiance. That assumes the Ed0 head is calibrated
   and cosine-corrected for in-air use, which the header suggests but does not
   prove. Confirm?
>A. I confirm

7. **320 nm is unusable for Rrs.** Its replicate CV is 138%, against 6-19% for
   the other visible channels. I plan to drop it. Agreed?
>A. I agree, drop it

8. **What products do you want?** Rrs(lambda) alone, or also water-leaving
   radiance Lw and normalized water-leaving radiance nLw? And do you want a
   BRDF / f-Q correction to nadir-viewing geometry, or is that beyond scope
   for the class?
>A. I want Rrs(lambda) alone, and no BRDF / f-Q correction to nadir-viewing geometry, but do comment on it in your report.

9. **Validation.** Two options I can see: compare against the Soka University
   work at this station (there is a 2022 master's thesis by Kaji on spectral
   composition of the euphotic zone in relation to remote-sensing reflectance
   at these waters), and/or look for a satellite match-up for 27 July 2026.
   Worth doing either?
>A. Let's hold off for now

10. **Deliverables.** I assume the same pattern as the Kd work -- extend
    `reports/attenuation_coefficients_2026.md` with an Rrs section, or a
    separate `reports/rrs_2026.md`, plus a third notebook. Which do you
    prefer?
>A. A new report named `reports/rrs_2026.md` and new notebooks.

## Logging

Append an entry to the **Logs** section of this file using the format:

```
### <Date> (Short summary of the work)

<Detailed description of the work and what you learned>
```

## Logs

### 2026-07-27 (Kd depth structure checked; ten questions posed before computing)

Task was to ask questions before calculating Kd for Station M. Rather than ask
blind, I wrote `victor_class/kd_structure.py` (run in `ocean14`) to test the
one assumption that decides the whole method: whether a single log-linear fit
of ln(EdZ/Ed0) against depth is an adequate model. It is not.

**Kd is strongly depth-dependent, and the same shape appears in all three
casts and at every visible wavelength.** Kd(490) runs 0.28 1/m in the top 5 m,
falls to a minimum of 0.074-0.090 1/m at 15-25 m, then rises again to
0.11-0.14 1/m below 30 m. That is a factor of ~3.5 from surface to mid-column.
The same pattern holds at 443 nm (0.40 -> 0.10 -> 0.15) and 555 nm
(0.19 -> 0.10 -> 0.13), so it is not a single-channel effect.

The residuals of a single 5-25 m fit confirm the one-layer model is wrong:
they are systematically curved, with mean residuals of +0.025, -0.041, -0.024
and +0.040 in successive 5 m bins and an RMS of 8% in linear terms. A single
Kd per cast would report a number that is wrong nearly everywhere in the
profile. This is why question 2 asks for a depth-resolved Kd(z) as the primary
product, with a layer-averaged value kept only for comparability.

**The near-surface excess is at least partly artifact.** Sample-to-sample
scatter in EdZ/Ed0 is 14.9% over 2-4 m against ~4% at 8-10, 18-20 and 28-30 m.
That signature -- high variance confined to the top few metres -- is what wave
focusing looks like. Whether the elevated 0-5 m Kd is *entirely* artifact or
partly a real surface layer is question 3, and it needs Victor's local
knowledge; I cannot settle it from these three casts alone.

**Unresolved from the file naming:** nothing in the data identifies "Station
M". The files carry no station name and no position. Question 1 asks whether
these three casts are Station M or whether a file is missing; I did not
proceed on the assumption.

Ten questions are posted in the Q&A/Kd section, each with a recommendation so
they can be answered quickly. No Kd product, report, or notebook was written
-- the prompt asks for questions first, and questions 2, 3 and 4 change the
numbers materially, so producing results now would mean redoing them.

### 2026-07-27 (Kd computed; report and notebooks written; noise-floor bug found and fixed)

Built the analysis (`victor_class/kd.py`), the figures
(`victor_class/kd_plots.py`), the report
(`reports/attenuation_coefficients_2026.md`) and two executed notebooks
(`notebooks/01_data_qc.ipynb`, `notebooks/02_kd_analysis.ipynb`, built by
`bin/make_notebooks.py`). All the answers above are implemented: down-cast
only, EdZ/Ed0, top 5 m excluded, per-channel deep cutoff, tilt flagged at
10 deg, negatives retained, fit-then-average over the three replicates.

**The headline number: Kd(490) = 0.095 +/- 0.002 1/m**, attenuation minimum at
490 nm, moderately clear coastal water. First optical depth 10.6 m; euphotic
depth ~49 m, which is deeper than the casts reached, so that one is an
extrapolation.

**The important thing I got wrong first.** My initial deep cutoff tested for
negative EdZ values, on the reasoning from the exploration phase that negatives
mark the noise floor. That works at 780 nm, where the floor is centred on zero.
It fails completely at 665 nm, where the floor sits at a small *positive*
offset -- the profile plateaus near 1e-3 uW/(cm^2 nm) below ~22 m and never
goes negative. The cutoff never fired, the fit ran straight through the
plateau, and Kd(665) came out at 0.28 1/m.

I caught it because 0.28 is **below the absorption coefficient of pure water**
at 665 nm (0.429). Since Kd = (a + bb)/mu_d >= a >= a_w, that is not a
questionable number, it is an impossible one. I have added that comparison to
the code as a standing check (`A_WATER` in `kd.py`), and rewritten the cutoff to
test *decay* rather than *level*, with a_w(lambda) itself as one of the three
triggers. That is physics rather than a tuned threshold, and after the fix
every retrievable channel satisfies Kd > a_w.

Two things changed as a result, both worth knowing:

- **320 nm was rescued.** Under the crude cutoff it had a replicate CV of 9.7%
  and I had it flagged uncertain alongside the NIR channels. With the corrected
  cutoff its CV is 1.9% and it sits 32x above the pure-water floor -- it is one
  of the better-determined channels. It is now retained rather than flagged.
- **710, 780 and 875 nm are not merely uncertain, they are unretrievable.**
  Their fitted Kd is 0.86x, 0.15x and 0.05x pure-water absorption, i.e. still
  impossible after the fix. Pure water attenuates 780 nm light to 1/e in 40 cm,
  so there is no NIR signal below a few metres to recover. The answer to
  question 5 asked for "uncertain" rather than "unreliable"; for these three
  the honest label is stronger than either, so the report marks them **not
  retrievable** and explains why. 16 of 19 channels survive.

**A second bug, caught by looking at the output.** `MIN_SPAN` was set equal to
`BIN_WIDTH` (both 5 m), so every depth-resolved bin -- which spans slightly
less than 5 m -- failed the minimum-span test and the entire Kd(z) product came
back silently as NaN. The figure was empty rather than wrong, which is how I
noticed. `MIN_SPAN` is now 3 m with a comment explaining why it must stay below
`BIN_WIDTH`.

**On the results themselves.** The depth structure is the real finding: Kd(490)
runs 0.195 at 5-10 m, falls to 0.078 at 20-25 m, and rises to ~0.10 below 25 m.
The relative variation is much stronger in the blue (factor 2.5) than in the
green (factor 1.6), which points at a depth-varying CDOM/phytoplankton
contribution rather than a change in the water itself. Because the per-channel
cutoffs differ, the layer-averaged spectrum averages different depth ranges at
different wavelengths, so I added a second spectrum over a common 5-15 m layer;
the two differ by 28% at 490 nm, which is worth knowing before anyone compares
these numbers with another instrument.

Tilt turned out to be a non-issue, and for an instructive reason: the high-tilt
samples sit almost entirely at the *bottom* of each cast, below the fit window
for most channels. Flagging at 10 deg changes Kd by less than 0.7% everywhere.

The monotonic cast-to-cast trend is folded into the replicate error bar as
agreed, but I noted in the report that the likely cause is a change in the
angular distribution of the incident light (thickening cloud makes it more
diffuse, lengthening photon paths and genuinely raising Kd), which Ed0
normalization does not remove. So sd_rep is an upper bound on random error, not
a pure one. Bootstrap was not run, per the answer to question 8; the report
notes where a block bootstrap over depth would add value.

The report's clearest recommendation for the next deployment is a **dark cast**.
It would let the noise floor be subtracted rather than avoided, extending every
channel's usable range, and would settle whether the Kd upturn below 25 m is
real structure or residual floor contamination.

### 2026-07-27 (Literature search: Station M is a published time-series station, and our results agree with it)

Searched the literature for attenuation coefficients at Station M, added §7
"Comparison with published measurements at Station M" to the report with a new
figure (`reports/figs/literature.png`), and wrote
`victor_class/literature.py`, which encodes the published values and computes
the comparison so it is reproducible rather than hand-copied. The Kd notebook
gained a matching section.

**Station M is not an ad-hoc site.** It is an established bio-optical
time-series station off the Manazuru Peninsula at **35 deg 09'49" N,
139 deg 10'33" E, bottom depth 120 m**, and the published light-penetration
work there is by **Victor S. Kuwahara** (Soka University) and co-workers
(Kuwahara, Toda & Taguchi; later Nozaki et al.). Given the name, the station
and the subject, this is almost certainly the class instructor's own station
and own publications -- an inference, not something I confirmed. If it holds,
it is worth knowing before drawing any comparison: the "literature" here is
then the same group, the same station, and probably the same instrument
lineage, so the agreement below is less independent than it looks.

**The comparison had to be set up carefully.** The published work reports
1% penetration depths, not Kd, so everything runs through z_1% = 4.605/Kd. More
importantly, a 1% depth encodes the *column-average* Kd from the surface down,
whereas our fits resolve Kd(z). Because Kd falls with depth here, our
upper-layer values should sit *above* the published column averages. So the
test is the sign and size of the offset, not equality -- a point I made
explicit in the report, because comparing them naively would look like a
disagreement.

**Ultraviolet: all three channels land inside the published range.** Our 320,
340 and 380 nm channels match published wavelengths exactly. Published 1%
depths of 14.9 +/- 9.5, 19.8 +/- 12.1 and 30.4 +/- 17.6 m imply column-average
Kd of 0.309, 0.233 and 0.151 1/m; we get 0.620, 0.323 and 0.200. Every value
falls inside the published seasonal range, and the ratios (2.01, 1.39, 1.32)
are largest at 320 nm, whose fit is confined to the top 16 m where Kd is
highest. Exactly the ordering the depth structure predicts.

**The euphotic depth is the sharper test, and it vindicates the depth-resolved
product.** The published PAR euphotic depth is 62 +/- 15 m. Our answer depends
entirely on which part of Kd(z) is used: the upper 5-15 m layer gives 38 m, the
full 5-35 m layer 49 m, and the deep 20-25 m layer **59 m**. The deep-layer
value is the right comparison, since the light field between 35 m and the 1%
level is governed by the deep Kd -- and 59 m against 62 +/- 15 m is close
agreement. Had I reported only a single upper-layer Kd, I would have concluded
this was an unusually turbid day, 39% off the published figure. This is the
best argument in the whole analysis for why Kd(z) rather than a single Kd was
the right primary product.

**Independent confirmation of the two-layer structure.** The published Station
M work reports that many of its seasonal irradiance profiles show *two distinct
attenuation coefficients within a single water column*, attributed to
chlorophyll pigments plus dissolved organic material in the upper layer. That
is an independent observation of the structure I found, and it supports the
CDOM reading of why the effect is strongest in the blue. The two-layer
structure at this station is a documented feature, not an artifact of this
day's data or of my processing.

**One genuine tension, and it is inside the literature rather than with our
data.** Long-term Secchi records for the Sagami Bay sub-area (1963-2018) fall
from ~20 m in January to ~7 m in July. The July value converts to
Kd_PAR ~ 0.21-0.24 1/m and a euphotic depth of 19-22 m -- two to three times
more attenuating than either our measurement or the published radiometry at
Station M. The January value, by contrast, converts to 54-64 m and agrees with
both. The likely reasons are that the Secchi record is bay-wide and weighted
toward the inner bay near the Tokyo conurbation, while Station M sits near the
bay mouth under clearer Kuroshio-influenced water, and that Secchi-to-Kd
conversion is a crude proxy with a non-constant coefficient. The report states
plainly that radiometry should be compared with radiometry, and that the
bay-wide Secchi climatology should not be used to claim these casts sampled
unusually clear water.

I also updated the caveat about missing station position: the coordinates are
now known from the literature rather than from the data, and the report
suggests writing them into the file header on future deployments.

### 2026-07-27 (Rrs feasibility checked; ten questions posed before computing)

Task was to ask questions before computing Rrs. As with Kd, I ran a diagnostic
first (`victor_class/rrs_explore.py`, no products written) so the questions
would rest on numbers. One result dominates everything else.

**Rrs needs exactly the layer the Kd analysis threw away.** Rrs comes from
Lu(0-), which has to be extrapolated up from the measured LuZ profile. Because
KLu varies with depth just as Kd does, the choice of fit layer changes the
answer by a **factor of four**: Rrs(490) is 0.00300 1/sr fitted over 2-8 m,
0.00101 over 5-15 m, and 0.00077 over 10-20 m. Fitting deeper systematically
underestimates Lu(0-), because the profile is steepest near the surface. The
shallowest layers also give the most physically plausible values -- Rrs(490)
~0.003 1/sr is a normal coastal number and 0.001 is low -- but they sit inside
the top 5 m excluded from the Kd work for wave focusing. There is no way to
dodge this, so question 1 asks how shallow Victor is willing to go, with my
recommendation being 2-8 m plus an explicit sensitivity analysis rather than a
consistent-but-biased 5-15 m.

**The red channels appear to be inelastically sourced.** KLu/Kd sits at
0.9-1.4 across the visible, as expected, but drops to **0.47-0.49 at 665, 670
and 683 nm**. Upwelling radiance decaying at half the rate of downwelling
irradiance is what Raman scattering and sun-induced chlorophyll fluorescence
look like -- light being generated in situ rather than merely attenuated. If
that reading is right, Lu in the red is not an exponential at all and
extrapolating it is invalid, which is question 3. It also offers a more
interesting use for 683 nm: treat it as a fluorescence signal rather than
forcing it into an Rrs retrieval.

Three smaller findings. **LuZ has no negative values anywhere** -- 0% in every
depth band at 443, 490, 555 and 665 nm -- unlike EdZ, so the noise-floor
machinery built for Kd does not transfer directly and LuZ will need its own
treatment. **Self-shading is small but not negligible in the red**: with an
assumed 5 cm collector radius the Gordon & Ding error is ~1-2% at 443-555 nm
but ~5% at 665 nm, so I have asked for the actual LuZ head radius rather than
guessing. And **320 nm is unusable for Rrs**, with a replicate CV of 138%
against 6-19% elsewhere.

The provisional spectrum is at least the right shape: green-peaked, maximum at
565 nm, which is what productive coastal water should look like. Replicate CV
is 6-10% in the blue-green, so the measurement precision is adequate -- the
uncertainty here is entirely methodological, not instrumental.

Ten questions are posted in the Q&A/Rrs section, each with a recommendation.
No Rrs product was computed: questions 1, 2 and 3 change the answer by more
than a factor of two, so producing numbers now would mean discarding them.

### 2026-07-27 (Rrs computed; report and two notebooks written; a diagnostic error caught and corrected)

Built `victor_class/rrs.py` and `victor_class/rrs_plots.py`, wrote
`reports/rrs_2026.md` with four figures, and added two executed notebooks
(`notebooks/03_rrs_method.ipynb`, `notebooks/04_rrs_results.ipynb`). All the
answers above are implemented: 2-8 m log-linear fit, red channels retained with
a caveat, no self-shading correction, 0.54 interface factor, Ed0 as Ed(0+),
320 nm dropped, Rrs only with a BRDF comment, validation deferred.

**Headline: the spectrum is green-peaked**, rising from 0.0018 1/sr at 443 nm
to **0.0066 1/sr at 565 nm** - productive, CDOM-rich coastal water. That agrees
with the Kd analysis, which found the steepest depth gradient and the
strongest CDOM-like signature in the blue. Rrs was retrieved at 15 of 19
channels.

**I had to correct a diagnostic error from the previous session.** In the Q&A I
reported KLu/Kd dropping to 0.47-0.49 in the red as evidence of inelastic
sources. That comparison was computed with both coefficients over 5-15 m, so it
was valid - but when I first wired it into `rrs.py` I compared KLu from the new
2-8 m fit layer against Kd from 5-15 m, which produced ratios reflecting the
Kd(z) gradient rather than anything about the light field. Fitting both over
matched layers changes the picture materially: in the red the ratio is
**0.86-0.94 over 2-8 m** but **0.47-0.49 over 5-15 m**. So the inelastic
signature is real, but it emerges at depth, where the elastic red signal has
been extinguished and the inelastic contribution - fed by the still-abundant
blue-green light - takes over. `klu_vs_kd()` now takes an explicit layer
argument and its docstring warns about the trap.

This is good news for the retrieval: the 2-8 m fit layer largely sidesteps the
inelastic problem, which is a second and independent argument for fitting
shallow, on top of the extrapolation-bias argument. The red values are more
defensible than I feared in the Q&A, though still flagged, since 625-683 nm
carry fit standard errors of 20-32%.

**The extrapolation uncertainty is the dominant one, and it is not small.**
Replicate scatter is 7-11%, but moving the fit layer moves Rrs by up to a
factor of four. The reassuring result is that the answer **converges** toward
the surface: 3-10 m to 2-8 m changes Rrs(490) by 29%, but 2-8 m to 2-6 m
changes it by only 1%. The shallow limit is a plateau rather than a runaway,
which is what should happen if the fit is approaching the true surface value
instead of chasing wave-focusing noise. The report therefore quotes **~30%
systematic uncertainty** (the spread across 2-6, 2-8 and 3-10 m) and says
plainly not to quote the replicate scatter alone.

Worth being explicit about the tension this creates: the Kd report excludes the
top 5 m as wave-focusing-contaminated, and the Rrs retrieval depends on exactly
that layer. The two reports are internally consistent in method but
deliberately disagree about which depths to trust, for reasons specific to each
quantity. These casts cannot resolve that, and I said so rather than papering
over it.

**An unplanned result: a clear chlorophyll fluorescence signal at 683 nm.**
Water absorption peaks near 670-680 nm, so Rrs there should be a local
minimum. Instead Rrs(683) = 0.00206 against 0.00102 at 665 and 0.00039 at 710.
Interpolating a baseline gives a **fluorescence line height of 1.29e-3 1/sr,
168% above baseline**. I added `fluorescence_line_height()` to compute it. It
is an independent confirmation of the inelastic interpretation - light at
683 nm is being generated, not reflected - and it suggests 683 nm is more
interesting as a fluorescence channel than as an Rrs channel, as I speculated
in question 3. It is a solid detection but a soft quantity: no conversion to
chlorophyll, and the largest fit standard error in the set.

One limitation to flag for the next deployment. Rrs is **still rising at
565 nm**, the longest clean wavelength, and 625 nm already carries the red
caveat, so the true spectral peak may lie beyond 565 nm and is unresolved by
this channel set. And the single most valuable addition would be deliberate
near-surface data between 0.5 and 2 m, which would pin the extrapolation down
directly rather than by a convergence argument.