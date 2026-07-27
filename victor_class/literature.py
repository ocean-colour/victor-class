""" Compare the 2026 Station M retrieval against published measurements.

Station M (35 deg 09'49" N, 139 deg 10'33" E, bottom depth 120 m) off the
Manazuru Peninsula is an established bio-optical time-series station, and the
published light-penetration work there is by Kuwahara and co-workers. Their
results are reported as 1% penetration depths rather than as Kd, so the
comparison runs through

    z_1%  =  ln(100) / Kd  =  4.605 / Kd

Note that a 1% depth encodes the *column-average* Kd from the surface down to
that depth, whereas our per-layer fits resolve Kd(z). Since Kd falls with depth
here, our upper-layer values are expected to sit above the published
column averages -- the comparison below tests whether the offset has the right
sign and size, not whether the numbers are equal.
"""

import numpy as np
import pandas as pd

from victor_class import kd as K

LN100 = np.log(100.0)

# --- Published values at Station M ----------------------------------------
# Kuwahara, Toda & Taguchi and co-workers: seasonal 1% penetration depths at
# Station M, mean +/- SD over the seasonal cycle. The euphotic depth is the
# 1% depth for PAR.
KUWAHARA_Z1 = {           # wavelength nm -> (mean 1% depth m, SD m)
    305: (10.8, 5.7),
    320: (14.9, 9.5),
    340: (19.8, 12.1),
    380: (30.4, 17.6),
}
KUWAHARA_ZEU = (62.0, 15.0)   # PAR euphotic depth, m

# Long-term Secchi depth for the Sagami Bay sub-area, 1963-2018 (Great Tokyo
# eutrophication study): ~20 m in January to ~7 m in July.
SECCHI_JULY = 7.0
SECCHI_JAN = 20.0
# Secchi-to-Kd conversion is a crude proxy; the two common coefficients
# bracket the plausible range.
SECCHI_COEFF = (1.44, 1.70)


def kd_from_z1(z1, sd=None):
    """Column-average Kd implied by a 1% penetration depth."""
    kd = LN100 / z1
    if sd is None:
        return kd, None, None
    # A symmetric spread in depth is asymmetric in Kd
    return kd, LN100 / (z1 + sd), LN100 / max(z1 - sd, 1e-6)


def comparison_table(res=None):
    """Our Kd against the published 1% depths, wavelength by wavelength."""
    res = res or K.run()
    s = res['spectrum'].set_index('wavelength')
    prof = res['profile']

    rows = []
    for wv, (z1, sd) in KUWAHARA_Z1.items():
        lit, lit_lo, lit_hi = kd_from_z1(z1, sd)
        if wv in s.index:
            ours_full = float(s.loc[wv, 'kd'])
            ours_upper = float(s.loc[wv, 'kd_common'])
            zbot = float(s.loc[wv, 'z_bot'])
        else:
            ours_full = ours_upper = zbot = np.nan
        rows.append(dict(
            wavelength=wv,
            lit_z1_m=z1, lit_z1_sd=sd,
            lit_kd=lit, lit_kd_lo=lit_lo, lit_kd_hi=lit_hi,
            ours_kd=ours_full, ours_layer_m=zbot, ours_kd_5_15=ours_upper,
            ratio=ours_full / lit if np.isfinite(ours_full) else np.nan,
            within_lit_range=(np.isfinite(ours_full) and
                              lit_lo <= ours_full <= lit_hi)))
    return pd.DataFrame(rows), prof


def euphotic_comparison(res=None):
    """Our euphotic depth, computed three ways, against the published 62 m.

    Which Kd you use matters enormously when Kd varies by a factor of 2.5 over
    the profile, and the published euphotic depth (62 m) is far below anything
    we sampled. The honest comparison uses the deep-layer Kd, since that is
    what governs the light field down to the 1% level.
    """
    res = res or K.run()
    s = res['spectrum'].set_index('wavelength')
    prof = res['profile']
    p490 = prof[prof.wavelength == 490].set_index('z_mid')['kd']

    out = {}
    out['upper 5-15 m'] = float(s.loc[490, 'kd_common'])
    out['full 5-35 m'] = float(s.loc[490, 'kd'])
    out['deep 20-25 m'] = float(p490.loc[22.5])
    rows = [dict(basis=k, kd=v, z_eu_m=LN100 / v) for k, v in out.items()]

    zeu, zsd = KUWAHARA_ZEU
    rows.append(dict(basis='published (Kuwahara, PAR)',
                     kd=LN100 / zeu, z_eu_m=zeu))
    return pd.DataFrame(rows), (zeu, zsd)


def secchi_comparison():
    """What the long-term July Secchi depth implies, for context."""
    rows = []
    for label, zsd in [('July climatology', SECCHI_JULY),
                       ('January climatology', SECCHI_JAN)]:
        for c in SECCHI_COEFF:
            rows.append(dict(season=label, secchi_m=zsd, coeff=c,
                             kd_par=c / zsd, z_eu_m=LN100 / (c / zsd)))
    return pd.DataFrame(rows)


def main():
    res = K.run()

    tab, _ = comparison_table(res)
    print('=== Our Kd vs published 1% penetration depths at Station M ===')
    print(f'{"nm":>5} {"lit z1%":>9} {"lit Kd":>8} {"lit range":>15} '
          f'{"our Kd":>8} {"our layer":>10} {"ratio":>6} {"in range":>9}')
    for _, r in tab.iterrows():
        rng = f'{r.lit_kd_lo:.3f}-{r.lit_kd_hi:.3f}'
        ours = 'n/a' if not np.isfinite(r.ours_kd) else f'{r.ours_kd:8.3f}'
        lay = ('n/a' if not np.isfinite(r.ours_layer_m)
               else f'5-{r.ours_layer_m:.0f} m')
        rat = '' if not np.isfinite(r.ratio) else f'{r.ratio:6.2f}'
        print(f'{r.wavelength:>5} {r.lit_z1_m:>5.1f}+/-{r.lit_z1_sd:<3.1f} '
              f'{r.lit_kd:8.3f} {rng:>15} {ours} {lay:>10} {rat} '
              f'{str(r.within_lit_range):>9}')

    eu, (zeu, zsd) = euphotic_comparison(res)
    print(f'\n=== Euphotic depth: published {zeu:.0f} +/- {zsd:.0f} m ===')
    for _, r in eu.iterrows():
        print(f'  {r.basis:<26} Kd(490)={r.kd:.4f}  z_eu={r.z_eu_m:5.1f} m')

    print('\n=== Secchi-derived Kd_PAR for the Sagami Bay sub-area ===')
    sec = secchi_comparison()
    for _, r in sec.iterrows():
        print(f'  {r.season:<22} Secchi {r.secchi_m:4.1f} m, '
              f'coeff {r.coeff:.2f} -> Kd_PAR {r.kd_par:.3f}, '
              f'z_eu {r.z_eu_m:4.1f} m')


if __name__ == '__main__':
    main()
