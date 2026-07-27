 # Explore the data

 ## Goals

 This file will explore data from Victor's ocean optics class.

 ## Context

You can find 3 casts with the CIOPS in the `data/` folder.  These are CSV files

 ## Prompts

 1. Read this file.  Examine the three CSV files in the `data/` folder that begin 
 `SagamiBay_CAST_`.  These are the three casts with the CIOPS.  Ask me questions about them in the Q&A section below.  Log your work in the Logs section below.

 2. Read this file.  I have answered your questions.  Now, write a context file `context.md` that summarizes what you have learned about the data.  Log your work in the Logs section below.

 ## Q&A

Questions from the 2026-07-27 first look at the three casts. Answers inline
under each, please.

1. **Science goal.** What are we ultimately computing from these casts?
   My assumption is diffuse attenuation Kd(lambda) from the EdZ profiles, and
   remote-sensing reflectance Rrs(lambda) from LuZ extrapolated to just below
   the surface (Lw / Ed0). Is that the target, or is this an instrument /
   methods exercise (e.g., self-shading, tilt, replicate scatter)?
>A. Yes, Kd is the main target.  If we can estimate Rrs, too, that is great

2. **Down-cast only, or both?** Each file is a full down-and-up profile
   (~90-100 s down at ~0.37 m/s, then the recovery). Standard practice is to
   fit Kd on the down-cast only. Should I drop the up-cast, or do you want the
   up-cast retained as an independent check?
>A. Right, do the down-cast only.

3. **Three casts: replicates or a transect?** All three were taken within
   ~8 minutes of each other and reach similar depths (37.6, 32.2, 33.7 m).
   Were they at the same station (i.e., true replicates to average / assess
   repeatability), or at different spots in Sagami Bay?
>A. They were at the same station, ie. true replicates to average / assess repeatability.

4. **Surface reference and the Ed0/EdZ pair.** Ed0 has zero negative values
   and is stable to a few percent, so it looks like a proper deck reference.
   Ed0(490) drifts downward across the three casts (157 -> 136 -> 124, with CV
   rising 3.9% -> 7.8% -> 6.8%), which reads like thinning/variable sun.
   Do you want EdZ normalized by Ed0 to remove that changing incident light,
   or should each cast be treated as-is?
>A. Yes, normalize by Ed0 to remove the changing incident light.

5. **Negative radiometry at depth.** 6-10% of EdZ values are negative,
   concentrated below ~27-30 m and in the UV (320 nm) and NIR (710/780/875 nm)
   channels -- i.e., the signal has attenuated into the instrument noise floor.
   How do you want these handled: clip to NaN, keep as-is for an honest
   noise estimate, or apply a dark offset (if so, is there a dark cast)?
>A. Keep as-is for an honest noise estimate.

6. **Tilt screening.** EdZ pitch is persistently around -6 to -7 deg with the
   95th percentile of |pitch| reaching 25-36 deg. The usual cutoff is 5 deg
   (some use 10 deg). Applying 5 deg strictly would remove a lot of these
   data. What threshold do you want, and should I flag rather than delete?
>A. Yes, flag rather than delete.

7. **Depth sensor and surface offset.** Minimum depth is 0.08-0.09 m, and the
   depth channel is LuZDepth (the pressure sensor on the LuZ head). Is there
   a known offset between that sensor and the radiometer collectors that I
   should apply before fitting Kd?
>A. I do not know, so don't worry about it.

8. **Deliverable format.** Should the output be plots plus a notebook for the
   class, or reduced data products (e.g., a per-cast Kd table written to disk)?
   And do you want the parser refactored into a reusable
   `victor_class/ciops.py` loader now that the format is understood?
>A. I will discuss this once we move on to the analysis.  For now, we are simply exploring.

## Logging

Append an entry to the **Logs** section of this file using the format:

```
### <Date> (Short summary of the work)

<Detailed description of the work and what you learned>
```

## Logs

### 2026-07-27 (First look at the three Sagami Bay CIOPS casts)

Wrote `victor_class/explore_casts.py` (run in the `ocean14` environment) to
parse and summarize the three `SagamiBay_CAST_*.csv` files, and posted eight
questions in the Q&A section above.

**File format.** Each file has a 65-line instrument header block terminated by
`End of Header`, then a normal CSV table. The header block is a per-channel
inventory (serial numbers, calibration dates, gain ratios, responsivities);
calibrations are mostly 2016 with a couple of 2025 replacements (LuZ780 was
recalibrated 2025/05/16, Ed0 heads 2025/05/23). Files are latin-1, not UTF-8 --
the micro sign and degree sign in the unit strings break a UTF-8 read.

**Contents.** 67 data columns: timing, `LuZDepth (m)`, roll/pitch for both the
Ed0 and EdZ frames, and three 19-channel radiometer arrays sharing a common
wavelength grid of 320, 340, 380, 395, 412, 443, 465, 490, 510, 532, 555, 565,
625, 665, 670, 683, 710, 780, 875 nm:
- `Ed0*` -- above-water downwelling irradiance (deck reference), uW/(cm^2 nm)
- `EdZ*` -- in-water downwelling irradiance, uW/(cm^2 nm)
- `LuZ*` -- in-water upwelling radiance, uW/(sr cm^2 nm)
plus `LuZTemp` in degrees C.

**Timing gotcha.** `DateTimeUTC` is a 12-hour clock whose AM/PM marker was
written in a non-ASCII locale and survives only as `??`, so casts 2 and 3
appear to run backwards through noon if parsed naively. `GeneralExcelTime`
(Excel serial day) is monotonic and unambiguous; the script derives all
elapsed time from it. Anyone re-reading these files should do the same.

**Per-cast summary** (sampling is 93 ms, ~10.7 Hz, in all three):

| Cast | Rows | Duration | Max depth | Descent | Ed0(490) mean, CV |
|------|------|----------|-----------|---------|-------------------|
| 001  | 2394 | 214 s    | 37.6 m    | 0.37 m/s| 156.8, 3.9% |
| 002  | 2794 | 248 s    | 32.2 m    | 0.36 m/s| 135.9, 7.8% |
| 003  | 2833 | 252 s    | 33.7 m    | 0.37 m/s| 123.5, 6.8% |

All three start at 09:55, 09:59, and 10:04 local on 2026/07/27 -- within about
eight minutes of each other -- and each is a complete down-and-up profile
(down-cast is roughly the first 1000 rows / 90-100 s, then recovery).

**What the data look like.** The light field behaves as expected: EdZ(490)
falls from ~100-116 near the surface to ~1 at the bottom of the cast, i.e.
roughly two decades over ~30 m. Ed0 has no negative values and is stable to a
few percent, so the deck reference is healthy, though its mean drops steadily
across the three casts (157 -> 136 -> 124) with elevated variability on casts 2
and 3, which suggests changing cloud cover during the sequence.

**Two data-quality issues worth deciding on.** (1) 6-10% of EdZ values are
negative; they are concentrated below ~27-30 m and in the 320 nm, 710/780/875
nm channels -- the classic signature of signal attenuating into the noise
floor, not a parsing error. (2) EdZ pitch sits persistently at -6 to -7 deg
with the 95th percentile of |pitch| reaching 25-36 deg, so a strict 5 deg tilt
screen would discard a large fraction of these profiles. Both are raised as
questions above.