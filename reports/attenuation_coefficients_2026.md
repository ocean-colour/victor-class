# Diffuse attenuation coefficients at Station M (Manazuru), 27 July 2026

**Data:** three replicate CIOPS casts, Sagami Bay, 09:55–10:08 local
**Analysis:** `victor_class/kd.py`, figures `victor_class/kd_plots.py`, run in the `ocean14` environment
**Tables:** `reports/tables/`  **Figures:** `reports/figs/`
**Notebooks:** `notebooks/01_data_qc.ipynb`, `notebooks/02_kd_analysis.ipynb`

---

## Summary

Kd(λ) was retrieved at 16 of the 19 CIOPS channels from three replicate casts.
The water is moderately clear coastal water with an attenuation minimum at
490 nm, **Kd(490) = 0.095 ± 0.002 m⁻¹**, giving a first optical depth of about
10.6 m and a euphotic depth near 49 m — deeper than the casts themselves
reached (32–38 m).

Three results are worth more than the numbers themselves:

1. **Kd is strongly depth-dependent.** It falls by a factor of ~2.5 from the
   5–10 m bin to a minimum at 20–25 m, then rises again below 25 m. A single
   Kd per cast describes no part of the profile well, so the depth-resolved
   Kd(z, λ) is the primary product here and the layer average is reported only
   for comparability.
2. **Three NIR channels are not retrievable at all** (710, 780, 875 nm). Their
   fitted Kd falls *below* the absorption coefficient of pure water, which is
   physically impossible, so the fits are measuring the instrument noise floor
   rather than light.
3. **Repeatability is excellent** — replicate scatter is 1–3% across the
   visible — but it is not random. Kd rises monotonically from cast 001 to
   cast 003 at nearly every wavelength (§6).

---

## 1. Method

Kd is the negative slope of the Ed0-normalized log profile,

    EdZ(z)/Ed0 = C·exp(−Kd·z)   ⟹   ln(EdZ/Ed0) = −Kd·z + ln C

fitted by ordinary least squares. The processing choices were agreed in
`claude_prompts/analyze_casts.md`:

| Step | Choice | Why |
|------|--------|-----|
| Cast direction | down-cast only | avoids wake and the disturbed up-cast |
| Normalization | EdZ ÷ Ed0, per wavelength | Ed0(490) fell 157→124 across the 8-minute sequence; normalizing removes that changing incident light |
| Surface layer | top **5 m excluded** | see §2 |
| Deep limit | per-channel noise-floor cutoff | see §3 |
| Tilt | **flagged at 10°**, not deleted | see §4 |
| Negatives | retained, not clipped | an honest noise estimate |
| Replicates | fit each cast, then average | the spread becomes the error bar |

### Two uncertainties, reported separately

- **se_fit** — the within-cast fit standard error, i.e. measurement precision.
- **sd_rep** — the standard deviation across the three casts, i.e.
  repeatability. This is the one quoted with the results.

The fit standard error needs care. The package descends at 0.37 m/s while
sampling at 10.7 Hz, so successive samples sit ~3.4 cm apart and are heavily
autocorrelated; a naive OLS standard error would be far too small. It is
inflated here by √(n/n_eff), with n_eff from the lag-1 autocorrelation of the
residuals. Even so, sd_rep is generally the larger of the two, which is the
expected result when replicate-to-replicate environmental variation dominates
instrument precision.

---

## 2. The near-surface layer is excluded

Kd in the top 5 m is roughly 3.5× its mid-column value at every wavelength and
in every cast. The sample-to-sample scatter in EdZ/Ed0 over 2–4 m is **14.9%**
against ~4% at 8–10 m and below, which is the signature of surface-wave
focusing rather than a property of the water. Ship shadow, package
self-shading, and the persistent −6 to −7° pitch bias plausibly contribute too,
and these three casts cannot separate them.

**The top 5 m is therefore excluded from all fits.** The consequence is that
none of the Kd values below apply to the near-surface layer, which is exactly
the layer that matters most for ocean-colour remote sensing. Any Rrs work built
on these casts will have to confront that layer directly rather than inherit a
Kd from here.

![Normalized irradiance profiles](figs/profiles.png)

*Shaded band = excluded surface layer; dotted line = noise-floor cutoff.*

---

## 3. The deep limit: a physics-based cutoff

The instrument shows **two different noise-floor behaviours**, and this drove
the main methodological revision of the analysis.

![Noise floor behaviour](figs/qc_floor.png)

- At **780 nm** the floor is centred on zero: EdZ crosses into negative values
  below ~18 m, so a simple negative-sample-rate test finds it.
- At **665 nm** the floor sits at a small *positive* offset — the profile
  plateaus near 1×10⁻³ µW cm⁻² nm⁻¹ below ~22 m and never goes negative. A
  negative-rate test is blind to this.
- At **490 nm** the floor is never reached within the cast.

An initial version of this analysis used the negative-rate test alone. It
returned **Kd(665) = 0.28 m⁻¹**, which is below the absorption coefficient of
pure water at that wavelength (0.429 m⁻¹) and therefore impossible: since
Kd = (a + b_b)/μ_d ≥ a ≥ a_w, no water can attenuate more slowly than pure
water. The fit was being dragged flat by the plateau.

The cutoff used here therefore tests **decay rather than level**. Walking down
in 1 m bins, a channel is cut at the shallowest depth where either

- more than 5% of raw EdZ samples in the bin are negative, **or**
- the local decay rate over the next 5 m falls below 25% of a clean reference
  rate measured at 5–15 m, **or**
- that local rate falls below a_w(λ) — a physical bound, not a tuned threshold.

The third criterion is what rescues the red channels. It is deliberately
conservative: at 665 nm it cuts at 15 m even though the plateau is not visually
obvious until ~22 m, because contamination measurably begins well before it
becomes visible. With it, every retrievable channel returns Kd > a_w.

---

## 4. Tilt

![Tilt QC](figs/qc_tilt.png)

Combined EdZ roll/pitch exceeds the strict 5° screen on **70–85%** of
down-cast rows but exceeds 10° on only **2–5%**. A 5° cut would discard most of
these profiles for no clear gain, so rows are flagged at 10°.

Removing the flagged rows changes Kd by **less than 0.7% at every wavelength**,
and by exactly zero for channels whose cutoff is shallow. The reason is
positional: the high-tilt samples sit almost entirely at the bottom of each
cast (median depth 31–37 m), where the package decelerates and is recovered, so
they fall below the fit window for most channels. Tilt is a non-issue for these
data, and the reported Kd values retain all rows.

---

## 5. Results

### Depth-resolved Kd(z) — the primary product

![Depth-resolved Kd](figs/kd_profile.png)

Kd (m⁻¹), 3-cast mean ± replicate standard deviation, 5 m bins:

| depth (m) | 380 nm | 443 nm | 490 nm | 555 nm |
|---|---|---|---|---|
| 5–10 | 0.367 ± 0.023 | 0.279 ± 0.022 | 0.195 ± 0.019 | 0.168 ± 0.017 |
| 10–15 | 0.231 ± 0.006 | 0.141 ± 0.006 | 0.100 ± 0.004 | 0.119 ± 0.003 |
| 15–20 | 0.159 ± 0.006 | 0.109 ± 0.005 | 0.087 ± 0.004 | 0.113 ± 0.004 |
| 20–25 | 0.165 ± 0.005 | 0.104 ± 0.004 | 0.078 ± 0.004 | 0.103 ± 0.005 |
| 25–30 | 0.215 ± 0.004 | 0.138 ± 0.003 | 0.099 ± 0.002 | 0.113 ± 0.001 |
| 30–35 | 0.244 | 0.144 | 0.103 | 0.116 |

(The 30–35 m bin exists only in cast 001, which alone reached that depth, so it
carries no replicate error bar.)

The shape is consistent across wavelengths: a steep decline from 5–10 m to a
minimum at 15–25 m, then a rise below 25 m. The **relative** structure is
strongest in the blue — Kd(490) varies by a factor of 2.5 across the profile
while Kd(555) varies by only 1.6 — which points to a depth-varying
CDOM/phytoplankton contribution rather than a change in the water itself.

The deep upturn below 25 m should be treated with more caution than the rest.
It survives the noise-floor cutoff, and it appears in all three casts, but it
is also where any residual floor contamination would push Kd in exactly that
direction. A dark cast would settle it.

### Layer-averaged Kd(λ)

![Kd spectrum](figs/kd_spectrum.png)

| nm | Kd (m⁻¹) | ± sd_rep | CV % | fit layer | Kd over 5–15 m | a_w | Kd/a_w | |
|---|---|---|---|---|---|---|---|---|
| 320 | 0.6199 | 0.0118 | 1.9 | 5–16 m | 0.615 | 0.0196 | 31.6 | |
| 340 | 0.3231 | 0.0057 | 1.8 | 5–28 m | 0.427 | 0.0089 | 36.3 | |
| 380 | 0.2002 | 0.0030 | 1.5 | 5–35 m | 0.267 | 0.0113 | 17.7 | |
| 395 | 0.1749 | 0.0038 | 2.2 | 5–35 m | 0.233 | 0.0084 | 20.8 | |
| 412 | 0.1603 | 0.0035 | 2.2 | 5–35 m | 0.214 | 0.0046 | 35.2 | |
| 443 | 0.1283 | 0.0032 | 2.5 | 5–35 m | 0.174 | 0.0071 | 18.2 | |
| 465 | 0.1094 | 0.0029 | 2.7 | 5–35 m | 0.146 | 0.0144 | 7.6 | |
| **490** | **0.0946** | **0.0024** | **2.6** | 5–35 m | 0.121 | 0.0150 | 6.3 | minimum |
| 510 | 0.0983 | 0.0024 | 2.4 | 5–35 m | 0.121 | 0.0325 | 3.0 | |
| 532 | 0.1052 | 0.0024 | 2.2 | 5–35 m | 0.123 | 0.0508 | 2.1 | |
| 555 | 0.1140 | 0.0023 | 2.0 | 5–35 m | 0.127 | 0.0596 | 1.9 | |
| 565 | 0.1178 | 0.0023 | 2.0 | 5–35 m | 0.130 | 0.0678 | 1.7 | |
| 625 | 0.3761 | 0.0034 | 0.9 | 5–17 m | 0.382 | 0.3240 | 1.16 | |
| 665 | 0.5015 | 0.0046 | 0.9 | 5–15 m | 0.502 | 0.4290 | 1.17 | |
| 670 | 0.4966 | 0.0043 | 0.9 | 5–15 m | 0.497 | 0.4390 | 1.13 | |
| 683 | 0.5158 | 0.0041 | 0.8 | 5–15 m | 0.516 | 0.4650 | 1.11 | |
| 710 | 0.6861 | 0.0328 | 4.8 | 5–15 m | 0.686 | 0.8000 | 0.86 | **not retrievable** |
| 780 | 0.3613 | 0.0224 | 6.2 | 5–15 m | 0.361 | 2.4700 | 0.15 | **not retrievable** |
| 875 | 0.2159 | 0.0164 | 7.6 | 5–15 m | 0.216 | 4.3000 | 0.05 | **not retrievable** |

a_w from Pope & Fry (1997) in the visible, Quickenden & Irvin (1980) in the UV,
Kou et al. (1993) in the NIR; approximate, used only as a physical floor.

**Read the two Kd columns together, not separately.** Because the per-channel
cutoffs differ (16 m at 320 nm, 35 m at 490 nm), the "fit layer" column averages
different depth ranges at different wavelengths — and since Kd falls with depth,
that alone biases the long-layer channels low. The common 5–15 m column removes
that effect and is the one to use for spectral shape or for comparison against
another instrument. The difference is not small: Kd(490) is 0.095 m⁻¹ over
5–35 m but 0.121 m⁻¹ over 5–15 m, a 28% difference driven entirely by which
depths were averaged.

**Derived quantities** (from the 5–35 m Kd(490) = 0.095 m⁻¹): first optical
depth 1/Kd = 10.6 m; euphotic depth 4.6/Kd ≈ 49 m. The casts reached only
32–38 m, so **the 1% light level was never sampled** and the euphotic depth is
an extrapolation.

### The three unretrievable channels

At 710, 780 and 875 nm the fitted Kd is 0.86×, 0.15× and 0.05× the absorption
of pure water. Values below 1.0 are impossible. Pure water alone attenuates
780 nm light to 1/e in 40 cm, so below a few metres there is essentially no NIR
signal left and the fit is measuring the instrument floor. These channels
should not be used, and no amount of reprocessing will recover them — the
information is not in the data.

The 320 nm channel is a different story. Under the earlier, cruder cutoff it
looked as unreliable as the NIR (replicate CV 9.7%). With the corrected cutoff
it has a CV of **1.9%** and sits 32× above the pure-water floor: it is one of
the better-determined channels, not one of the worst. It is retained.

---

## 6. Repeatability, and a trend inside it

![Replicate agreement](figs/replicates.png)

Replicate scatter is 0.8–2.7% across the visible, rising to 4.8–7.6% for the
three unretrievable NIR channels. For an in-water radiometric profile this is
good agreement, and it is the best evidence that the processing chain is sound.

But the scatter is **not random**. Cast 001 sits below the mean at nearly every
wavelength, cast 002 near it, and cast 003 above — a monotonic drift over eight
minutes, in the same direction as the falling Ed0. Two candidates:

- **Real change** — a different water parcel advecting past the station.
- **Residual illumination effect** — Ed0 normalization corrects for the *amount*
  of incident light but not for changes in its *angular distribution*.
  Increasing cloud makes the incident field more diffuse, which lengthens the
  mean photon path and genuinely raises Kd. This is a known effect, and Ed0
  normalization does not remove it.

The second is the more economical explanation given that Ed0 fell 21% and its
variability rose over the same period. As agreed, the trend is folded into the
replicate error bar rather than corrected, but it means **sd_rep should be read
as an upper bound on random error** — part of it is this systematic drift.
Anyone using these numbers for a formal error budget should know that.

---

## 7. Caveats and next steps

1. **No near-surface Kd.** The top 5 m is excluded, so these results say
   nothing about the layer that dominates the remote-sensing signal.
2. **The euphotic depth is extrapolated**, not measured — the casts stop at
   32–38 m against a ~49 m estimate.
3. **The deep upturn below 25 m is unverified.** A dark cast would separate
   real structure from residual floor contamination, and would also let the
   floor be subtracted rather than avoided, extending every channel's usable
   range. This is the single most valuable addition to the next deployment.
4. **Bootstrap uncertainties** were not run. The autocorrelation correction
   applied here handles the main statistical problem, and replicate spread
   dominates anyway, so the gain would be modest — but a block bootstrap over
   depth would give a distribution-free check on both, and is worth doing if
   these numbers are going into a publication.
5. **No station position** is recorded in the files.
6. **Rrs** has not been attempted. It needs LuZ extrapolated to just below the
   surface — precisely into the 0–5 m layer excluded here — so the near-surface
   question in caveat 1 has to be answered first.

---

## Reproducing

```bash
conda activate ocean14
python -m victor_class.kd         # tables -> reports/tables/
python -m victor_class.kd_plots   # figures -> reports/figs/
```

Or open the notebooks in `notebooks/`, which import the same functions.
