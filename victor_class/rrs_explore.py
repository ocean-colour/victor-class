""" Is Rrs retrievable from these casts, and what decides the answer?

Diagnostic only -- writes no products. Rrs needs upwelling radiance
extrapolated to just below the surface,

    Rrs(lambda) = Lw(0+) / Ed(0+) ~= 0.54 * Lu(0-) / Ed0

and Lu(0-) comes from extrapolating the measured LuZ profile upward. The whole
retrieval therefore leans on the top few metres -- exactly the layer excluded
from the Kd analysis for wave focusing. This script quantifies how much that
costs before we commit to a method.
"""

import os

import numpy as np

from victor_class import kd as K

# Radiance leaving the water: transmission through the interface divided by
# the n^2 law for radiance. The standard value for a flat sea.
LW_FACTOR = 0.54


def klu_and_lu0(df, wv, z0, z1):
    """Fit ln(LuZ/Ed0) over [z0, z1); return (KLu, Lu0_over_Ed0, n)."""
    depth = df['depth']
    ratio = K.channel(df, 'LuZ', wv) / K.channel(df, 'Ed0', wv)
    m = (depth >= z0) & (depth < z1) & (ratio > 0)
    if m.sum() < 30:
        return np.nan, np.nan, int(m.sum())
    slope, intercept = np.polyfit(depth[m], np.log(ratio[m]), 1)
    return -slope, float(np.exp(intercept)), int(m.sum())


def main():
    files = K.cast_files()
    dfs = [K.load_downcast(f) for f in files]
    names = [os.path.basename(f).split('_')[2] for f in files]
    waves = K.wavelengths(dfs[0])

    print('=== LuZ data quality: negative fraction by depth band ===')
    d = dfs[0]
    for wv in (443, 490, 555, 665):
        luz = K.channel(d, 'LuZ', wv)
        parts = []
        for z0, z1 in [(0, 5), (5, 15), (15, 25), (25, 40)]:
            m = (d['depth'] >= z0) & (d['depth'] < z1)
            parts.append(f'{z0}-{z1}m:{100*(luz[m] < 0).mean():.0f}%')
        print(f'  {wv} nm  ' + '  '.join(parts))

    print('\n=== KLu vs Kd, 5-15 m, 3-cast mean (1/m) ===')
    res = K.run()
    s = res['spectrum'].set_index('wavelength')
    print(f'{"nm":>5} {"KLu":>8} {"Kd":>8} {"KLu/Kd":>8}')
    for wv in waves:
        vals = [klu_and_lu0(df, wv, 5, 15)[0] for df in dfs]
        klu = np.nanmean(vals)
        kd = float(s.loc[wv, 'kd_common'])
        if np.isfinite(klu) and np.isfinite(kd):
            print(f'{wv:>5} {klu:8.3f} {kd:8.3f} {klu/kd:8.2f}')

    print('\n=== How much does the extrapolation layer matter? ===')
    print('Rrs(490) = 0.54 * Lu(0-)/Ed0, by choice of fit layer:')
    layers = [(2, 8), (3, 10), (5, 10), (5, 15), (5, 20), (10, 20)]
    for wv in (443, 490, 555):
        print(f'  --- {wv} nm ---')
        base = None
        for z0, z1 in layers:
            rr = []
            for df in dfs:
                _, lu0, _ = klu_and_lu0(df, wv, z0, z1)
                rr.append(LW_FACTOR * lu0)
            rr = np.array(rr)
            if base is None:
                base = rr.mean()
            print(f'    {z0:2d}-{z1:2d} m: Rrs = {rr.mean():.5f} 1/sr  '
                  f'(spread {100*rr.std(ddof=1)/rr.mean():4.1f}%, '
                  f'{100*(rr.mean()/base - 1):+6.1f}% vs 2-8 m)')

    print('\n=== Provisional Rrs spectrum (5-15 m extrapolation) ===')
    print(f'{"nm":>5} {"Rrs":>9} {"CV%":>6}')
    for wv in waves:
        rr = []
        for df in dfs:
            _, lu0, _ = klu_and_lu0(df, wv, 5, 15)
            rr.append(LW_FACTOR * lu0)
        rr = np.array(rr, dtype=float)
        if np.isfinite(rr).all():
            print(f'{wv:>5} {rr.mean():9.5f} '
                  f'{100*rr.std(ddof=1)/rr.mean():6.1f}')

    print('\n=== Self-shading scale (Gordon & Ding 1992, order of magnitude) ===')
    print('error ~ 1 - exp(-k*a*R); with instrument radius R and absorption a.')
    print('Using a ~ Kd (upper bound on a) and R = 0.05 m, k ~ 2:')
    for wv in (443, 490, 555, 665):
        a = float(s.loc[wv, 'kd_common'])
        print(f'  {wv} nm: a<={a:.3f} 1/m -> shading error <= '
              f'{100*(1 - np.exp(-2*a*0.05)):.1f}%')


if __name__ == '__main__':
    main()
