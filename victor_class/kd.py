""" Diffuse attenuation coefficients Kd(z, lambda) for Station M (Manazuru).

Method, following the decisions recorded in claude_prompts/analyze_casts.md:

  * down-cast only (start of file to maximum depth)
  * EdZ normalized by the deck reference Ed0 before fitting, which removes the
    changing incident light across the ~8 minute cast sequence
  * the top SURFACE_EXCLUDE metres are dropped -- Kd there is ~3.5x the
    mid-column value and the sample scatter is ~4x larger, i.e. wave focusing
  * a per-channel deep cutoff at the onset of the instrument noise floor
  * package tilt flagged (not deleted) at TILT_FLAG degrees; Kd is computed
    both ways so the sensitivity is visible
  * Kd fitted per cast, then averaged over the three replicates

Kd is the negative slope of ln(EdZ/Ed0) against depth:

    EdZ(z) / Ed0 = C exp(-Kd z)   ->   ln(EdZ/Ed0) = -Kd z + ln C
"""

import glob
import os

import numpy as np
import pandas as pd

DATA_DIR = os.path.join(os.path.dirname(__file__), '..', 'data')

# --- Method parameters -----------------------------------------------------
SURFACE_EXCLUDE = 5.0    # m; top layer dropped (wave focusing / near-surface)
TILT_FLAG = 10.0         # deg; combined EdZ roll/pitch
NEG_FRAC_LIMIT = 0.05    # per 1 m bin; zero-centred noise floor trigger
REF_SPAN = 10.0          # m; clean reference layer below SURFACE_EXCLUDE
DECAY_WINDOW = 5.0       # m; window for the local decay rate
DECAY_FRAC = 0.25        # local rate below this fraction of the reference
                         # rate means the profile has stopped decaying
COMMON_BOTTOM = 15.0     # m; layer common to all retrievable channels
BIN_WIDTH = 5.0          # m; depth bins for the resolved Kd(z)
MIN_SAMPLES = 30         # minimum samples for a fit
MIN_SPAN = 3.0           # m; minimum depth span for a fit. Must stay BELOW
                         # BIN_WIDTH: a 5 m bin spans slightly less than 5 m,
                         # so an equal value rejects every depth-resolved bin.

# Channels flagged uncertain: noise-floor dominated (see the report)
UNCERTAIN_CHANNELS = (320, 710, 780, 875)

# Absorption of pure water, 1/m, at the CIOPS channel wavelengths.
# Pope & Fry (1997) across the visible; Quickenden & Irvin (1980) in the UV;
# Kou et al. (1993) in the NIR. Approximate -- used only as a physical floor.
# Kd = (a + bb) / mu_d >= a, so any Kd below a_w is unphysical and indicates
# the fit is being driven by the instrument noise floor rather than by light.
A_WATER = {320: 0.0196, 340: 0.0089, 380: 0.0113, 395: 0.0084, 412: 0.00455,
           443: 0.00707, 465: 0.0144, 490: 0.0150, 510: 0.0325, 532: 0.0508,
           555: 0.0596, 565: 0.0678, 625: 0.3240, 665: 0.4290, 670: 0.4390,
           683: 0.4650, 710: 0.8000, 780: 2.4700, 875: 4.3000}


def load_cast(csv_file: str) -> pd.DataFrame:
    """Load one CIOPS cast, skipping the instrument header block.

    Files are latin-1. DateTimeUTC is a 12-hour clock whose AM/PM marker was
    lost in encoding, so all timing comes from GeneralExcelTime instead.
    """
    with open(csv_file, encoding='latin-1') as f:
        for iline, line in enumerate(f):
            if line.startswith('End of Header'):
                break
    df = pd.read_csv(csv_file, skiprows=iline + 1, encoding='latin-1')
    df['time_s'] = (df['GeneralExcelTime'] -
                    df['GeneralExcelTime'].iloc[0]) * 86400.
    df['depth'] = df['LuZDepth (m)']
    roll = df[[c for c in df.columns if c.startswith('EdZRoll')][0]]
    pitch = df[[c for c in df.columns if c.startswith('EdZPitch')][0]]
    df['tilt'] = np.hypot(roll, pitch)
    return df


def downcast(df: pd.DataFrame) -> pd.DataFrame:
    """Rows from the start of the file to maximum depth."""
    return df.loc[:df['depth'].idxmax()].copy()


def load_downcast(csv_file: str) -> pd.DataFrame:
    return downcast(load_cast(csv_file))


def wavelengths(df: pd.DataFrame) -> list:
    """The 19 channel wavelengths, in nm."""
    return sorted(int(c[3:6]) for c in df.columns
                  if c.startswith('EdZ') and c[3].isdigit())


def channel(df: pd.DataFrame, prefix: str, wv: int) -> pd.Series:
    return df[[c for c in df.columns if c.startswith(f'{prefix}{wv}')][0]]


def noise_cutoff(df: pd.DataFrame, wv: int) -> float:
    """Depth at which channel `wv` reaches its noise floor.

    The instrument shows two distinct floor behaviours, and a usable cutoff
    has to catch both:

      * a floor centred on zero (e.g. 780 nm), where EdZ starts going
        negative -- caught by the negative-sample rate; and
      * a floor at a small POSITIVE offset (e.g. 665 nm, which plateaus near
        1e-3 uW/(cm^2 nm) below ~25 m), where EdZ never turns negative but
        stops decaying -- invisible to a negative-rate test, and the reason
        an earlier version of this function returned Kd(665) below the
        absorption of pure water.

    So the test is on *decay*, not on level. Walking down in 1 m bins, the
    cutoff is the shallowest depth at which either
      (a) more than NEG_FRAC_LIMIT of raw EdZ samples in the bin are negative,
    or
      (b) the local decay rate over the next DECAY_WINDOW metres falls below
          DECAY_FRAC of the rate measured in a clean reference layer just
          below the surface exclusion, or
      (c) that local rate falls below the absorption of pure water at this
          wavelength. Since Kd = (a + bb) / mu_d >= a >= a_w, a profile
          decaying more slowly than pure water alone permits is not light --
          it is floor. This trigger is physics rather than a tuned threshold,
          and it is what catches the gradual approach to the floor in the
          red channels (625-683 nm) that (b) alone misses.

    Returns the maximum depth of the cast if no trigger fires.
    """
    depth = df['depth'].to_numpy()
    edz = channel(df, 'EdZ', wv).to_numpy()
    ratio = edz / channel(df, 'Ed0', wv).to_numpy()
    zmax = float(depth.max())

    # 1 m binned medians of the normalized profile -- robust to single spikes
    edges = np.arange(np.floor(depth.min()), np.ceil(zmax) + 1.0, 1.0)
    zc, med, negfrac = [], [], []
    for z0 in edges:
        m = (depth >= z0) & (depth < z0 + 1.0)
        if m.sum() >= 10:
            zc.append(z0 + 0.5)
            med.append(np.median(ratio[m]))
            negfrac.append((edz[m] < 0).mean())
    zc, med, negfrac = np.array(zc), np.array(med), np.array(negfrac)

    def local_rate(z0, z1):
        """Decay rate of the binned profile over [z0, z1), or NaN."""
        m = (zc >= z0) & (zc < z1) & (med > 0)
        if m.sum() < 3:
            return np.nan
        return -np.polyfit(zc[m], np.log(med[m]), 1)[0]

    ref = local_rate(SURFACE_EXCLUDE, SURFACE_EXCLUDE + REF_SPAN)
    for z0, nf in zip(zc, negfrac):
        if z0 < SURFACE_EXCLUDE + REF_SPAN:
            continue
        if nf > NEG_FRAC_LIMIT:
            return float(z0 - 0.5)
        rate = local_rate(z0 - 0.5, z0 - 0.5 + DECAY_WINDOW)
        if not np.isfinite(rate):
            continue
        if np.isfinite(ref) and rate < DECAY_FRAC * ref:
            return float(z0 - 0.5)
        if rate < A_WATER.get(wv, 0.0):
            return float(z0 - 0.5)
    return zmax


def fit_kd(depth, ratio):
    """Log-linear Kd with an autocorrelation-corrected standard error.

    Returns (kd, se, n_used, n_eff). The package descends at ~0.37 m/s while
    sampling at 10.7 Hz, so successive samples are ~3.4 cm apart and heavily
    autocorrelated. The naive OLS standard error would therefore be far too
    small; it is inflated here by sqrt(n / n_eff) using the lag-1
    autocorrelation of the fit residuals.
    """
    ok = np.asarray(ratio > 0) & np.isfinite(np.asarray(ratio))
    z = np.asarray(depth)[ok]
    y = np.log(np.asarray(ratio)[ok])
    n = z.size
    if n < MIN_SAMPLES or (z.max() - z.min()) < MIN_SPAN:
        return np.nan, np.nan, n, np.nan

    slope, intercept = np.polyfit(z, y, 1)
    resid = y - (slope * z + intercept)

    sxx = ((z - z.mean()) ** 2).sum()
    s2 = (resid ** 2).sum() / (n - 2)
    se_naive = np.sqrt(s2 / sxx)

    # Lag-1 autocorrelation of the residuals -> effective sample size
    r1 = np.corrcoef(resid[:-1], resid[1:])[0, 1]
    r1 = float(np.clip(r1, 0.0, 0.999))
    n_eff = n * (1 - r1) / (1 + r1)
    se = se_naive * np.sqrt(n / max(n_eff, 2.0))

    return -slope, se, n, n_eff


def cast_kd(csv_file: str, apply_tilt: bool = False) -> dict:
    """Kd products for one cast.

    Returns a dict with the layer-averaged Kd(lambda) and the depth-resolved
    Kd(z, lambda), plus the per-channel cutoff depths.
    """
    df = load_downcast(csv_file)
    name = os.path.basename(csv_file).split('_')[2]
    use = df[df['tilt'] <= TILT_FLAG] if apply_tilt else df

    spectrum, profile, cutoffs = [], [], {}
    for wv in wavelengths(df):
        # Cutoff comes from the full down-cast, not the tilt-screened subset,
        # so the usable depth range does not shift with the screening choice.
        zcut = noise_cutoff(df, wv)
        cutoffs[wv] = zcut

        depth = use['depth']
        ratio = channel(use, 'EdZ', wv) / channel(use, 'Ed0', wv)
        layer = (depth >= SURFACE_EXCLUDE) & (depth <= zcut)

        kd, se, n, n_eff = fit_kd(depth[layer], ratio[layer])

        # Same fit over a layer common to every channel, so that the spectrum
        # can be compared wavelength-to-wavelength without the Kd(z) gradient
        # leaking in through the differing per-channel cutoffs.
        common = (depth >= SURFACE_EXCLUDE) & (depth <= COMMON_BOTTOM)
        kd_c, se_c, _, _ = (fit_kd(depth[common], ratio[common])
                            if zcut >= COMMON_BOTTOM else (np.nan,) * 4)

        spectrum.append(dict(cast=name, wavelength=wv, kd=kd, se=se,
                             kd_common=kd_c, se_common=se_c,
                             n=n, n_eff=n_eff, z_top=SURFACE_EXCLUDE,
                             z_bot=zcut,
                             uncertain=wv in UNCERTAIN_CHANNELS))

        # Depth-resolved Kd(z)
        z0 = SURFACE_EXCLUDE
        while z0 + BIN_WIDTH <= zcut + 1e-9:
            m = (depth >= z0) & (depth < z0 + BIN_WIDTH)
            kdz, sez, nz, _ = fit_kd(depth[m], ratio[m])
            profile.append(dict(cast=name, wavelength=wv,
                                z_top=z0, z_bot=z0 + BIN_WIDTH,
                                z_mid=z0 + BIN_WIDTH / 2,
                                kd=kdz, se=sez, n=nz,
                                uncertain=wv in UNCERTAIN_CHANNELS))
            z0 += BIN_WIDTH

    return dict(name=name, spectrum=pd.DataFrame(spectrum),
                profile=pd.DataFrame(profile), cutoffs=cutoffs,
                n_rows=len(df), n_used=len(use),
                tilt_frac_5=float((df['tilt'] > 5).mean()),
                tilt_frac_10=float((df['tilt'] > TILT_FLAG).mean()))


def combine(frames: list, keys: list) -> pd.DataFrame:
    """Fit-then-average across the three replicate casts.

    Two uncertainties are carried, because they measure different things:
      * se_fit  -- mean within-cast fit standard error (measurement precision)
      * sd_rep  -- standard deviation across the three casts (repeatability,
                   which also absorbs the monotonic cast-to-cast trend)
    """
    allf = pd.concat(frames, ignore_index=True)
    g = allf.groupby(keys)
    agg = dict(kd=('kd', 'mean'),
               sd_rep=('kd', lambda x: x.std(ddof=1)),
               se_fit=('se', 'mean'),
               n_casts=('kd', 'count'),
               uncertain=('uncertain', 'first'))
    if 'kd_common' in allf.columns:
        agg.update(kd_common=('kd_common', 'mean'),
                   sd_rep_common=('kd_common', lambda x: x.std(ddof=1)),
                   z_bot=('z_bot', 'mean'))
    out = g.agg(**agg).reset_index()
    out['cv_rep'] = 100 * out['sd_rep'] / out['kd']
    if 'wavelength' in out.columns:
        out['a_water'] = out['wavelength'].map(A_WATER)
        # A retrieval that decays more slowly than pure water is not light.
        out['retrievable'] = out['kd'] > out['a_water']
    return out


def cast_files() -> list:
    return sorted(glob.glob(os.path.join(DATA_DIR, 'SagamiBay_CAST_*.csv')))


def run(apply_tilt: bool = False) -> dict:
    """Full analysis over the three casts."""
    results = [cast_kd(f, apply_tilt=apply_tilt) for f in cast_files()]
    spectrum = combine([r['spectrum'] for r in results], ['wavelength'])
    profile = combine([r['profile'] for r in results],
                      ['wavelength', 'z_mid', 'z_top', 'z_bot'])
    return dict(casts=results, spectrum=spectrum, profile=profile,
                per_cast_spectrum=pd.concat([r['spectrum'] for r in results],
                                            ignore_index=True),
                per_cast_profile=pd.concat([r['profile'] for r in results],
                                           ignore_index=True))


def main():
    out_dir = os.path.join(os.path.dirname(__file__), '..', 'reports', 'tables')
    os.makedirs(out_dir, exist_ok=True)

    res = run(apply_tilt=False)
    res_tilt = run(apply_tilt=True)

    res['spectrum'].to_csv(os.path.join(out_dir, 'kd_spectrum.csv'),
                           index=False, float_format='%.5f')
    res['profile'].to_csv(os.path.join(out_dir, 'kd_profile.csv'),
                          index=False, float_format='%.5f')
    res['per_cast_spectrum'].to_csv(
        os.path.join(out_dir, 'kd_spectrum_per_cast.csv'),
        index=False, float_format='%.5f')

    # Tilt sensitivity
    sens = res['spectrum'][['wavelength', 'kd']].merge(
        res_tilt['spectrum'][['wavelength', 'kd']],
        on='wavelength', suffixes=('_all', '_tilt'))
    sens['pct_change'] = 100 * (sens['kd_tilt'] - sens['kd_all']) / sens['kd_all']
    sens.to_csv(os.path.join(out_dir, 'kd_tilt_sensitivity.csv'),
                index=False, float_format='%.5f')

    print('Layer-averaged Kd, 3-cast mean. "full" = 5 m to the per-channel')
    print(f'cutoff; "common" = 5-{COMMON_BOTTOM:.0f} m for every channel.')
    print(f'{"nm":>5} {"Kd_full":>8} {"sd_rep":>8} {"CV%":>6} {"z_bot":>6} '
          f'{"Kd_5-15":>8} {"tilt d%":>8}  flag')
    for _, r in res['spectrum'].iterrows():
        d = sens.loc[sens.wavelength == r.wavelength, 'pct_change'].iloc[0]
        flag = ('NOT RETRIEVABLE' if not r.retrievable
                else 'uncertain' if r.uncertain else '')
        kc = '     nan' if not np.isfinite(r.kd_common) else f'{r.kd_common:8.4f}'
        print(f'{int(r.wavelength):>5} {r.kd:8.4f} {r.sd_rep:8.4f} '
              f'{r.cv_rep:6.1f} {r.z_bot:6.1f} {kc} {d:+8.2f}  {flag}')

    print('\nPhysical floor check -- Kd must exceed pure-water absorption:')
    print(f'{"nm":>5} {"Kd":>8} {"a_water":>8} {"Kd/a_w":>8}  verdict')
    for _, r in res['spectrum'].iterrows():
        aw = A_WATER[int(r.wavelength)]
        ratio = r.kd / aw
        verdict = 'UNPHYSICAL' if ratio < 1 else ''
        print(f'{int(r.wavelength):>5} {r.kd:8.4f} {aw:8.4f} {ratio:8.2f}  '
              f'{verdict}')

    print('\nPer-channel noise-floor cutoff depth (m):')
    for r in res['casts']:
        cut = ', '.join(f'{w}:{z:.0f}' for w, z in r['cutoffs'].items())
        print(f'  CAST {r["name"]}: {cut}')

    print('\nTilt: rows exceeding 5 / 10 deg')
    for r, rt in zip(res['casts'], res_tilt['casts']):
        print(f'  CAST {r["name"]}: {100*r["tilt_frac_5"]:.0f}% / '
              f'{100*r["tilt_frac_10"]:.0f}%  '
              f'({rt["n_used"]} of {rt["n_rows"]} rows kept at 10 deg)')
    # Where in the water column does the high tilt occur?
    for f in cast_files():
        d = load_downcast(f)
        hi = d[d['tilt'] > TILT_FLAG]
        if len(hi):
            print(f'  CAST {os.path.basename(f).split("_")[2]}: '
                  f'tilt>{TILT_FLAG:.0f} deg spans '
                  f'{hi["depth"].min():.1f}-{hi["depth"].max():.1f} m '
                  f'(median {hi["depth"].median():.1f} m)')

    print(f'\nTables written to {os.path.normpath(out_dir)}')


if __name__ == '__main__':
    main()
