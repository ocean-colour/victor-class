# Context — Sagami Bay CIOPS casts

**Date written:** 2026-07-27
**Data:** `data/SagamiBay_CAST_{001,002,003}_260727_*_URC.csv` (3 files, 5.8 MB)
**Instrument:** CIOPS — Biospherical-style profiling radiometer package
**Explorer script:** `victor_class/explore_casts.py` (run in the `ocean14` env)

Everything below was established from the files themselves plus the answers in
`claude_prompts/explore.md`. Section 6 records the agreed reduction choices.

## 1. Goal

Primary target is the **diffuse attenuation coefficient Kd(lambda)**;
**Rrs(lambda)** from the LuZ profiles is a secondary target if it can be
supported. The three casts are **true replicates at one station**, taken to be
averaged and to assess repeatability.

## 2. File format

Each CSV is two blocks:

1. **Instrument header** — line 1 `Start of Header` through line 66
   `End of Header`. One row per channel with serial number, model, calibration
   date, gain ratios, responsivity, switch points, and per-head temperature and
   line voltage. Useful metadata, not needed for the reduction.
2. **Data table** — line 67 is the column header, data follow.

Two parsing traps, both handled in `load_cast()`:

- **Encoding is latin-1, not UTF-8.** The micro sign and degree sign in the
  unit strings raise a `UnicodeDecodeError` on a default read.
- **`DateTimeUTC` is unusable.** It is a 12-hour clock whose AM/PM marker was
  written in a non-ASCII locale and survives only as `??`. Parsed naively,
  casts 2 and 3 run *backwards* through noon (a nonsense −42952 s duration).
  Use **`GeneralExcelTime`** (Excel serial day) instead — it is monotonic and
  unambiguous. `DateTime` (local, 24-hour) is fine for display.

## 3. Columns (67 total)

| Group | Columns | Units |
|-------|---------|-------|
| Timing | `GeneralExcelTime`, `DateTime`, `DateTimeUTC`, `Millisecond (ms)` | — |
| Depth | `LuZDepth (m)` — pressure sensor on the LuZ head | m |
| Attitude | `Ed0Roll`, `Ed0Pitch`, `EdZRoll`, `EdZPitch` | deg |
| `Ed0*` | Above-water downwelling irradiance (deck reference), 19 channels | uW/(cm² nm) |
| `EdZ*` | In-water downwelling irradiance, 19 channels | uW/(cm² nm) |
| `LuZ*` | In-water upwelling radiance, 19 channels | uW/(sr cm² nm) |
| Housekeeping | `LuZTemp` | °C |

All three arrays share one wavelength grid (nm):

    320  340  380  395  412  443  465  490  510  532  555  565  625  665  670  683  710  780  875

**No latitude/longitude in the files.** Station position has to come from
elsewhere if it is needed.

## 4. Cast inventory

Sampling is 93 ms (~10.7 Hz) in all three. Each file is a complete
down-and-up profile; the down-cast is the first ~1000 rows.

| Cast | Rows | Local start | Duration | Max depth | Down-cast rows | Descent |
|------|------|-------------|----------|-----------|----------------|---------|
| 001 | 2394 | 09:55:37 | 214 s | 37.6 m | 1126 | 0.37 m/s |
| 002 | 2794 | 09:59:28 | 248 s | 32.2 m |  991 | 0.36 m/s |
| 003 | 2833 | 10:03:58 | 252 s | 33.7 m | 1028 | 0.37 m/s |

All three fall inside eight minutes on 2026/07/27.

## 5. What the data look like

**Surface reference is healthy.** Ed0 has zero negative values in any channel.
But Ed0(490) declines across the sequence — 156.8, 135.9, 123.5 — with CV
rising from 3.9% to 7.8%/6.8%, i.e. thinning or variable sun over the ~8
minutes. This is exactly why the casts get normalized by Ed0 (§6).

**Vertical structure.** EdZ(490) falls from ~110 near the surface to ~1 at the
bottom of the cast, about two decades over 30 m.

**Negatives are the noise floor, not a bug.** 6–10% of EdZ values are negative,
concentrated below ~27–30 m and in the 320 nm and 710/780/875 nm channels —
where the water column has attenuated the signal into the instrument noise.
LuZ negatives are 0.2–7.6%.

**Tilt is large.** EdZ tilt (roll/pitch combined) exceeds the strict 5° screen
on **70–85%** of down-cast rows, but exceeds 10° on only **2–5%**. A 5° cut
would gut these profiles; a 10° cut costs almost nothing. Pitch has a
persistent −6 to −7° bias, which looks like a package trim issue rather than
sea state.

## 6. Agreed reduction choices

From the Q&A in `claude_prompts/explore.md`:

| Decision | Choice |
|----------|--------|
| Cast direction | **Down-cast only** (start of file to max depth) |
| Incident-light drift | **Normalize EdZ by Ed0** before fitting |
| Negative values | **Keep as-is** — an honest noise estimate, do not clip |
| Tilt | **Flag, do not delete** (threshold still open — see §8) |
| Depth-sensor offset | None known; ignore for now |
| Replicates | Same station — average, and use the spread as an error bar |
| Deliverables | Deferred; this stage is exploration only |

## 7. First-cut Kd — the data support the goal

Log-linear fit of ln(EdZ/Ed0) vs depth over a clean 5–25 m layer, down-cast
only, per cast:

| nm | cast 001 | cast 002 | cast 003 | CV | usable (ratio > 0) |
|-----|---------|----------|----------|-----|------|
| 320 | 0.635 | 0.593 | 0.523 | 9.7% | 66% |
| 340 | 0.321 | 0.333 | 0.343 | 3.3% | 100% |
| 380 | 0.196 | 0.205 | 0.214 | 4.5% | 100% |
| 395 | 0.170 | 0.179 | 0.187 | 4.8% | 100% |
| 412 | 0.155 | 0.163 | 0.171 | 4.8% | 100% |
| 443 | 0.126 | 0.132 | 0.139 | 4.8% | 100% |
| 465 | 0.107 | 0.113 | 0.118 | 4.7% | 100% |
| **490** | **0.092** | **0.097** | **0.101** | **4.3%** | 100% |
| 510 | 0.097 | 0.101 | 0.104 | 3.8% | 100% |
| 532 | 0.103 | 0.108 | 0.110 | 3.3% | 100% |
| 555 | 0.112 | 0.116 | 0.118 | 2.6% | 100% |
| 565 | 0.116 | 0.120 | 0.122 | 2.4% | 100% |
| 625 | 0.348 | 0.352 | 0.355 | 0.9% | 100% |
| 665 | 0.400 | 0.404 | 0.402 | 0.4% | 100% |
| 670 | 0.361 | 0.365 | 0.365 | 0.7% | 100% |
| 683 | 0.369 | 0.374 | 0.374 | 0.8% | 100% |
| 710 | 0.391 | 0.662 | 0.552 | 25.5% | 83% |
| 780 | 0.368 | 0.322 | 0.277 | 14.0% | 82% |
| 875 | 0.256 | 0.240 | 0.211 | 9.7% | 85% |

Reading of this:

- **The spectrum is physically sensible.** A clean minimum at 490 nm rising
  monotonically into both the UV and the red is the expected shape.
- **Kd(490) = 0.097 ± 0.004 1/m** across the three replicates (4.3% scatter).
  That is moderately clear coastal water — first optical depth ~10 m,
  euphotic depth (4.6/Kd) ~47 m.
- **The casts do not reach the euphotic depth.** Max depth is 32–38 m against a
  ~47 m euphotic depth, so the 1% light level is below the deepest data.
- **320 nm and 710/780/875 nm should not be trusted.** Their replicate CV is
  10–26%, and the fitted NIR values (0.2–0.7 1/m) are far below the ~2–3 1/m
  that pure-water absorption alone demands at those wavelengths — the fit is
  being driven by the noise floor, not by signal. The 15 channels from 340 to
  683 nm are solid, with replicate CV under 5%.
- Cast-to-cast Kd rises monotonically 001 → 002 → 003 in nearly every visible
  channel. Worth checking whether this is real (water mass) or residual
  sun-angle/cloud effect that Ed0 normalization did not fully remove.

## 8. Open items

1. **Tilt threshold.** Flagging is agreed; the cutoff is not. 10° is the
   defensible choice here (costs 2–5% of rows, where 5° costs 70–85%).
2. **Fit layer.** 5–25 m was chosen by eye for this first look. The shallow
   limit should account for near-surface wave focusing and the deep limit for
   where each channel hits its noise floor — likely wavelength-dependent.
3. **Rrs path.** Not yet attempted. Requires extrapolating LuZ to just below
   the surface, then propagating through the interface — the strong tilt and
   possible self-shading both bear on this.
4. **Station position** is absent from the files.
5. **The monotonic Kd trend** across the three replicates (see §7).
