""" Remote-sensing reflectance Rrs(lambda) for Station M (Manazuru).

    Rrs(lambda) = Lw(0+) / Ed(0+) = LW_FACTOR * Lu(0-) / Ed0

Lu(0-) is obtained by extrapolating the measured upwelling radiance profile to
the surface. Method, following the answers in claude_prompts/analyze_casts.md:

  * down-cast only, Lu normalized by the Ed0 deck reference
  * log-linear fit of ln(LuZ/Ed0) against depth over FIT_TOP..FIT_BOT metres,
    kept as shallow as the data allow because a deeper fit biases Rrs low
  * package tilt screened at 10 deg, plus iterative sigma clipping to reject
    wave-focusing spikes, which are the price of fitting this close to the
    surface
  * flat-sea interface factor, LW_FACTOR = (1 - rho) / n^2
  * no self-shading correction (the collector radius is unknown); its
    magnitude is estimated separately by `self_shading_scale()`
  * 320 nm dropped; the red channels retained with a caveat

The layer-choice sensitivity is computed alongside the result, because it is
the dominant uncertainty and larger than anything instrumental.
"""

import os

import numpy as np
import pandas as pd

from victor_class import kd as K

# --- Method parameters -----------------------------------------------------
FIT_TOP = 2.0            # m; shallowest usable depth
FIT_BOT = 8.0            # m; deeper than this biases Rrs low
LW_FACTOR = 0.54         # (1 - rho)/n^2 with rho = 0.021, n = 1.34, flat sea
TILT_FLAG = 10.0         # deg, as for Kd
CLIP_SIGMA = 3.0         # sigma clipping of ln-residuals
CLIP_ITERS = 3
MIN_SAMPLES = 30

DROPPED = (320,)                        # replicate CV 138%, unusable
RED_CAVEAT = (625, 665, 670, 683)       # inelastic sources; see the report
NIR = (710, 780, 875)                   # no retrievable signal at all

# Layers used for the sensitivity analysis; the first is the adopted one.
SENSITIVITY_LAYERS = [(2, 8), (2, 6), (3, 10), (5, 10), (5, 15), (10, 20)]


def fit_lu0(depth, ratio):
    """Log-linear fit of ln(Lu/Ed0) vs depth, with sigma clipping.

    Returns (Lu0_over_Ed0, KLu, rel_se, n_used). `rel_se` is the fractional
    standard error on Lu(0-), inflated for autocorrelation the same way as in
    the Kd analysis -- samples 3.4 cm apart are not independent.
    """
    z = np.asarray(depth, dtype=float)
    r = np.asarray(ratio, dtype=float)
    ok = np.isfinite(r) & (r > 0)
    z, y = z[ok], np.log(r[ok])
    if z.size < MIN_SAMPLES:
        return np.nan, np.nan, np.nan, int(z.size)

    keep = np.ones(z.size, dtype=bool)
    for _ in range(CLIP_ITERS):
        slope, intercept = np.polyfit(z[keep], y[keep], 1)
        resid = y - (slope * z + intercept)
        sd = resid[keep].std()
        new = np.abs(resid) < CLIP_SIGMA * sd
        if new.sum() < MIN_SAMPLES or (new == keep).all():
            break
        keep = new

    zk, yk = z[keep], y[keep]
    n = zk.size
    slope, intercept = np.polyfit(zk, yk, 1)
    resid = yk - (slope * zk + intercept)

    sxx = ((zk - zk.mean()) ** 2).sum()
    s2 = (resid ** 2).sum() / max(n - 2, 1)
    se_int = np.sqrt(s2 * (1.0 / n + zk.mean() ** 2 / sxx))

    r1 = np.corrcoef(resid[:-1], resid[1:])[0, 1] if n > 3 else 0.0
    r1 = float(np.clip(r1, 0.0, 0.999))
    n_eff = n * (1 - r1) / (1 + r1)
    se_int *= np.sqrt(n / max(n_eff, 2.0))

    return float(np.exp(intercept)), -float(slope), float(se_int), int(n)


def cast_rrs(csv_file, z0=FIT_TOP, z1=FIT_BOT, apply_tilt=True):
    """Rrs(lambda) for one cast."""
    df = K.load_downcast(csv_file)
    name = os.path.basename(csv_file).split('_')[2]
    use = df[df['tilt'] <= TILT_FLAG] if apply_tilt else df
    depth = use['depth']
    layer = (depth >= z0) & (depth < z1)

    rows = []
    for wv in K.wavelengths(df):
        ratio = K.channel(use, 'LuZ', wv) / K.channel(use, 'Ed0', wv)
        lu0, klu, rel_se, n = fit_lu0(depth[layer], ratio[layer])
        rows.append(dict(cast=name, wavelength=wv,
                         rrs=LW_FACTOR * lu0, klu=klu,
                         rel_se=rel_se, n=n,
                         dropped=wv in DROPPED,
                         red_caveat=wv in RED_CAVEAT,
                         nir=wv in NIR))
    return pd.DataFrame(rows)


def run(z0=FIT_TOP, z1=FIT_BOT):
    """Rrs over the three replicate casts: fit each, then average."""
    per_cast = pd.concat([cast_rrs(f, z0, z1) for f in K.cast_files()],
                         ignore_index=True)
    g = per_cast.groupby('wavelength')
    spec = g.agg(rrs=('rrs', 'mean'),
                 sd_rep=('rrs', lambda x: x.std(ddof=1)),
                 klu=('klu', 'mean'),
                 rel_se=('rel_se', 'mean'),
                 dropped=('dropped', 'first'),
                 red_caveat=('red_caveat', 'first'),
                 nir=('nir', 'first')).reset_index()
    spec['cv_rep'] = 100 * spec['sd_rep'] / spec['rrs']
    spec['usable'] = ~(spec['dropped'] | spec['nir'])
    return dict(spectrum=spec, per_cast=per_cast, layer=(z0, z1))


def layer_sensitivity():
    """Rrs across candidate fit layers -- the dominant uncertainty."""
    frames = []
    for z0, z1 in SENSITIVITY_LAYERS:
        s = run(z0, z1)['spectrum'][['wavelength', 'rrs']].copy()
        s['layer'] = f'{z0}-{z1} m'
        s['z0'], s['z1'] = z0, z1
        frames.append(s)
    out = pd.concat(frames, ignore_index=True)
    base = out[out.layer == f'{FIT_TOP:.0f}-{FIT_BOT:.0f} m'].set_index(
        'wavelength')['rrs']
    out['pct_vs_adopted'] = 100 * (
        out['rrs'].values / base.loc[out['wavelength']].values - 1)
    return out


def self_shading_scale(radius_m=0.05):
    """Order-of-magnitude self-shading error, Gordon & Ding (1992).

    error ~ 1 - exp(-k * a * R). The collector radius is unknown, so this is
    reported as an uncertainty rather than applied as a correction. Kd is used
    as an upper bound on the absorption coefficient a.
    """
    kd = K.run()['spectrum'].set_index('wavelength')
    rows = []
    for wv, r in kd.iterrows():
        a_max = float(r['kd_common'])
        if np.isfinite(a_max):
            rows.append(dict(wavelength=wv, a_upper_bound=a_max,
                             shading_pct=100 * (1 - np.exp(-2 * a_max *
                                                           radius_m))))
    return pd.DataFrame(rows)


def klu_vs_kd(z0=FIT_TOP, z1=FIT_BOT):
    """KLu against Kd -- the diagnostic for inelastic sources in the red.

    Both coefficients MUST be fitted over the same depth layer. Comparing KLu
    from a shallow layer against Kd from a deeper one produces a ratio that
    reflects the Kd(z) gradient rather than anything about the light field,
    and would invent an inelastic signal where there is none.
    """
    dfs = [K.load_downcast(f) for f in K.cast_files()]
    rows = []
    for wv in K.wavelengths(dfs[0]):
        klus, kds = [], []
        for df in dfs:
            use = df[df['tilt'] <= TILT_FLAG]
            depth = use['depth']
            m = (depth >= z0) & (depth < z1)
            lu = K.channel(use, 'LuZ', wv) / K.channel(use, 'Ed0', wv)
            ed = K.channel(use, 'EdZ', wv) / K.channel(use, 'Ed0', wv)
            klus.append(fit_lu0(depth[m], lu[m])[1])
            kds.append(K.fit_kd(depth[m], ed[m])[0])
        klu, kd = np.nanmean(klus), np.nanmean(kds)
        if np.isfinite(klu) and np.isfinite(kd):
            rows.append(dict(wavelength=wv, klu=klu, kd=kd, ratio=klu / kd,
                             layer=f'{z0:.0f}-{z1:.0f} m'))
    return pd.DataFrame(rows)


def fluorescence_line_height(spec=None):
    """Chlorophyll fluorescence line height at 683 nm.

    Pure water absorbs most strongly around 670-680 nm, so Rrs there should be
    a local MINIMUM. If Rrs(683) instead rises above a baseline interpolated
    across it, the excess is light generated in the water -- sun-induced
    chlorophyll fluorescence. FLH is that excess.
    """
    spec = spec if spec is not None else run()['spectrum']
    s = spec.set_index('wavelength')['rrs']
    lo, peak, hi = 665, 683, 710
    frac = (peak - lo) / (hi - lo)
    baseline = s[lo] + frac * (s[hi] - s[lo])
    return dict(rrs_683=float(s[peak]), baseline=float(baseline),
                flh=float(s[peak] - baseline),
                rrs_665=float(s[lo]), rrs_710=float(s[hi]))


def main():
    out_dir = os.path.join(os.path.dirname(__file__), '..', 'reports', 'tables')
    os.makedirs(out_dir, exist_ok=True)

    res = run()
    spec = res['spectrum']
    sens = layer_sensitivity()
    shade = self_shading_scale()

    spec.to_csv(os.path.join(out_dir, 'rrs_spectrum.csv'), index=False,
                float_format='%.6f')
    res['per_cast'].to_csv(os.path.join(out_dir, 'rrs_per_cast.csv'),
                           index=False, float_format='%.6f')
    sens.to_csv(os.path.join(out_dir, 'rrs_layer_sensitivity.csv'),
                index=False, float_format='%.6f')

    print(f'Rrs (1/sr), fit layer {FIT_TOP:.0f}-{FIT_BOT:.0f} m, 3-cast mean')
    print(f'{"nm":>5} {"Rrs":>10} {"sd_rep":>9} {"CV%":>6} {"KLu":>7} '
          f'{"fit se%":>8}  note')
    for _, r in spec.iterrows():
        note = ('dropped' if r.dropped else 'NO SIGNAL' if r.nir
                else 'red: inelastic caveat' if r.red_caveat else '')
        print(f'{int(r.wavelength):>5} {r.rrs:10.5f} {r.sd_rep:9.5f} '
              f'{r.cv_rep:6.1f} {r.klu:7.3f} {100*r.rel_se:8.1f}  {note}')

    peak = spec[spec.usable & ~spec.red_caveat]
    imax = peak['rrs'].idxmax()
    print(f'\nSpectral peak at {int(peak.loc[imax, "wavelength"])} nm, '
          f'Rrs = {peak.loc[imax, "rrs"]:.5f} 1/sr')

    print('\nLayer sensitivity -- the dominant uncertainty (% vs adopted):')
    piv = sens[sens.wavelength.isin([443, 490, 555])].pivot_table(
        index='layer', columns='wavelength', values='pct_vs_adopted')
    order = [f'{a}-{b} m' for a, b in SENSITIVITY_LAYERS]
    print(piv.reindex(order).round(1).to_string())

    print('\nSelf-shading magnitude (not corrected; radius assumed 5 cm):')
    for _, r in shade[shade.wavelength.isin([443, 490, 555, 665])].iterrows():
        print(f'  {int(r.wavelength)} nm: <= {r.shading_pct:.1f}%')

    print('\nKLu / Kd over matched layers -- inelastic-source diagnostic:')
    shallow = klu_vs_kd(FIT_TOP, FIT_BOT).set_index('wavelength')
    deep = klu_vs_kd(5, 15).set_index('wavelength')
    print(f'{"nm":>5} {"2-8 m":>8} {"5-15 m":>8}')
    for wv in shallow.index:
        flag = '  <-- inelastic at depth' if deep.loc[wv, 'ratio'] < 0.7 else ''
        print(f'{int(wv):>5} {shallow.loc[wv, "ratio"]:8.2f} '
              f'{deep.loc[wv, "ratio"]:8.2f}{flag}')

    flh = fluorescence_line_height(spec)
    print(f'\nChlorophyll fluorescence at 683 nm:')
    print(f'  Rrs(665)={flh["rrs_665"]:.5f}, Rrs(683)={flh["rrs_683"]:.5f}, '
          f'Rrs(710)={flh["rrs_710"]:.5f}')
    print(f'  baseline at 683 = {flh["baseline"]:.5f}, '
          f'line height = {flh["flh"]:.5f} 1/sr '
          f'({100*flh["flh"]/flh["baseline"]:.0f}% above baseline)')

    print(f'\nTables written to {os.path.normpath(out_dir)}')


if __name__ == '__main__':
    main()
