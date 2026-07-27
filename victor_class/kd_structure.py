""" Is Kd depth-dependent in the Sagami Bay casts?

A single log-linear fit of ln(EdZ/Ed0) vs depth assumes one homogeneous
layer. This script checks that assumption before we commit to a Kd method:
it fits Kd in sliding depth windows, and reports the residual structure of
the whole-profile fit. Diagnostic only -- no products are written.
"""

import glob
import os

import numpy as np

from victor_class.explore_casts import DATA_DIR, load_cast, downcast


def kd_in_window(depth, ratio, z0, z1):
    """Log-linear Kd over [z0, z1); NaN if too few positive samples."""
    ok = (depth >= z0) & (depth < z1) & (ratio > 0)
    if ok.sum() < 30:
        return np.nan, ok.sum()
    slope = np.polyfit(depth[ok], np.log(ratio[ok]), 1)[0]
    return -slope, ok.sum()


def main():
    files = sorted(glob.glob(os.path.join(DATA_DIR, 'SagamiBay_CAST_*.csv')))
    edges = [(0, 5), (5, 10), (10, 15), (15, 20), (20, 25), (25, 30), (30, 40)]

    for wv in (443, 490, 555):
        print(f'\n===== Kd({wv}) in depth windows (1/m) =====')
        print(f'{"window":>10} ' + ' '.join(f'{"c00"+str(i+1):>8}'
                                            for i in range(len(files))))
        for z0, z1 in edges:
            row = []
            for csv_file in files:
                df = downcast(load_cast(csv_file))
                depth = df['LuZDepth (m)']
                edz = df[[c for c in df.columns
                          if c.startswith(f'EdZ{wv}')][0]]
                ed0 = df[[c for c in df.columns
                          if c.startswith(f'Ed0{wv}')][0]]
                kd, _ = kd_in_window(depth, edz / ed0, z0, z1)
                row.append(kd)
            print(f'{z0:4.0f}-{z1:<5.0f} ' +
                  ' '.join('     nan' if np.isnan(v) else f'{v:8.3f}'
                           for v in row))

    # Residual structure of a single whole-profile fit (cast 001, 490 nm)
    print('\n===== Residuals of a single 5-25 m fit, cast 001, 490 nm =====')
    df = downcast(load_cast(files[0]))
    depth = df['LuZDepth (m)']
    edz = df[[c for c in df.columns if c.startswith('EdZ490')][0]]
    ed0 = df[[c for c in df.columns if c.startswith('Ed0490')][0]]
    ratio = edz / ed0
    ok = (depth > 5) & (depth < 25) & (ratio > 0)
    coef = np.polyfit(depth[ok], np.log(ratio[ok]), 1)
    resid = np.log(ratio[ok]) - np.polyval(coef, depth[ok])
    print(f'RMS residual in ln-space: {resid.std():.4f} '
          f'({100*resid.std():.1f}% in linear terms)')
    for z0, z1 in [(5, 10), (10, 15), (15, 20), (20, 25)]:
        m = (depth[ok] >= z0) & (depth[ok] < z1)
        print(f'  {z0:2d}-{z1:2d} m: mean residual = {resid[m].mean():+.4f}')

    # How noisy is a single sample?  (wave focusing near the surface)
    print('\n===== Sample-to-sample scatter of EdZ(490)/Ed0(490) =====')
    for z0, z1 in [(2, 4), (8, 10), (18, 20), (28, 30)]:
        m = (depth >= z0) & (depth < z1)
        if m.sum() > 10:
            r = ratio[m]
            print(f'  {z0:2d}-{z1:2d} m: n={m.sum():4d}, '
                  f'CV={100*r.std()/r.mean():5.1f}%')


if __name__ == '__main__':
    main()
