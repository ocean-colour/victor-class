""" First-look exploration of the three CIOPS casts from Sagami Bay.

Parses the Biospherical-style CSV files (instrument header block ending at
'End of Header', then a data table) and prints a per-cast summary:
timing, depth coverage, descent rate, tilt, and radiometry sanity checks.
"""

import glob
import os

import numpy as np
import pandas as pd

DATA_DIR = os.path.join(os.path.dirname(__file__), '..', 'data')


def load_cast(csv_file: str) -> pd.DataFrame:
    """Load one CIOPS cast, skipping the instrument header block."""
    with open(csv_file, encoding='latin-1') as f:
        for iline, line in enumerate(f):
            if line.startswith('End of Header'):
                break
    df = pd.read_csv(csv_file, skiprows=iline + 1, encoding='latin-1')
    # DateTimeUTC uses a 12-hour clock whose AM/PM marker (Japanese
    # locale) was lost in encoding ('??'), so it is ambiguous across noon.
    # GeneralExcelTime (Excel serial day, local clock) is monotonic and
    # unambiguous -- use it for all timing.
    df['time_s'] = (df['GeneralExcelTime'] -
                    df['GeneralExcelTime'].iloc[0]) * 86400.
    return df


def summarize(csv_file: str):
    df = load_cast(csv_file)
    name = os.path.basename(csv_file)
    depth_col = 'LuZDepth (m)'
    depth = df[depth_col]
    t = df['time_s']
    dt_s = t.iloc[-1] - t.iloc[0]

    print(f'\n===== {name} =====')
    print(f'Rows: {len(df)},  Columns: {df.shape[1]}')
    print(f'Local start: {df["DateTime"].iloc[0]},  duration {dt_s:.0f} s')
    print(f'Median sample interval: {t.diff().median()*1000:.0f} ms')
    print(f'Depth: min={depth.min():.2f} m, max={depth.max():.2f} m, '
          f'start={depth.iloc[0]:.2f} m, end={depth.iloc[-1]:.2f} m')

    # Descent rate over the down-cast (surface to max depth)
    imax = depth.idxmax()
    down = df.loc[:imax]
    dz = down[depth_col].iloc[-1] - down[depth_col].iloc[0]
    ddt = down['time_s'].iloc[-1] - down['time_s'].iloc[0]
    print(f'Down-cast: {len(down)} rows, {dz:.1f} m in {ddt:.0f} s '
          f'-> mean descent {dz/max(ddt, 1e-3):.2f} m/s')

    # Tilt of the in-water frame
    for col in df.columns:
        if col.startswith('EdZRoll') or col.startswith('EdZPitch'):
            print(f'{col.split()[0]}: median={df[col].median():.1f}, '
                  f'95th pct |x|={df[col].abs().quantile(0.95):.1f} deg')

    # Radiometry sanity: surface reference and in-water channels
    for prefix, label in [('Ed0', 'Surface irradiance Ed0'),
                          ('EdZ', 'In-water irradiance EdZ'),
                          ('LuZ', 'Upwelling radiance LuZ')]:
        chans = [c for c in df.columns
                 if c.startswith(prefix) and c[len(prefix)].isdigit()]
        vals = df[chans]
        neg_frac = (vals < 0).to_numpy().mean()
        print(f'{label}: {len(chans)} channels '
              f'({chans[0].split()[0][len(prefix):]}-'
              f'{chans[-1].split()[0][len(prefix):]} nm), '
              f'{100*neg_frac:.1f}% negative values')

    # Where do the negatives live?  (dark/noise floor at depth vs. UV bands)
    edz = [c for c in df.columns if c.startswith('EdZ') and c[3].isdigit()]
    neg_any = (df[edz] < 0).any(axis=1)
    if neg_any.any():
        print(f'  negatives: median depth={depth[neg_any].median():.1f} m; '
              f'worst channels='
              f'{list((df[edz] < 0).mean().nlargest(3).index.str.split().str[0])}')

    # Ed0 stability at a mid-visible band (490 nm) — clouds/ship shadow check
    ed0_490 = df[[c for c in df.columns if c.startswith('Ed0490')][0]]
    print(f'Ed0(490): mean={ed0_490.mean():.1f}, CV={100*ed0_490.std()/ed0_490.mean():.1f}%')

    # In-water signal at depth: EdZ(490) near surface vs at max depth
    edz_490 = df[[c for c in df.columns if c.startswith('EdZ490')][0]]
    near_surf = edz_490[depth < depth.min() + 2].median()
    at_depth = edz_490[depth > depth.max() - 2].median()
    print(f'EdZ(490): median near-surface={near_surf:.3g}, '
          f'median at max depth={at_depth:.3g}')


def main():
    files = sorted(glob.glob(os.path.join(DATA_DIR, 'SagamiBay_CAST_*.csv')))
    for csv_file in files:
        summarize(csv_file)


if __name__ == '__main__':
    main()
