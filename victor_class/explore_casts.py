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


def downcast(df: pd.DataFrame) -> pd.DataFrame:
    """Rows from the start of the file to maximum depth."""
    return df.loc[:df['LuZDepth (m)'].idxmax()]


def feasibility(files: list):
    """Check that the agreed reduction path works: down-cast only, EdZ/Ed0,
    tilt flagged (not deleted), negatives left in place.
    """
    print('\n\n===== Down-cast / tilt / Kd feasibility =====')
    kds = {}
    for csv_file in files:
        df = downcast(load_cast(csv_file))
        name = os.path.basename(csv_file).split('_')[2]
        depth = df['LuZDepth (m)']
        tilt = np.hypot(df[[c for c in df.columns if c.startswith('EdZRoll')][0]],
                        df[[c for c in df.columns if c.startswith('EdZPitch')][0]])
        f5 = (tilt > 5).mean()
        f10 = (tilt > 10).mean()

        # Ed0-normalized EdZ at 490 nm, log-linear fit over a clean layer
        edz = df[[c for c in df.columns if c.startswith('EdZ490')][0]]
        ed0 = df[[c for c in df.columns if c.startswith('Ed0490')][0]]
        ratio = edz / ed0
        ok = (depth > 5) & (depth < 25) & (ratio > 0)
        # ln(EdZ/Ed0) = -Kd * z + const
        kd, _ = np.polyfit(depth[ok], np.log(ratio[ok]), 1)
        kds[name] = -kd
        print(f'CAST {name}: {len(df)} down-cast rows, '
              f'tilt>5deg {100*f5:.0f}%, tilt>10deg {100*f10:.0f}%, '
              f'Kd(490)={-kd:.3f} 1/m over 5-25 m (n={ok.sum()})')

    vals = np.array(list(kds.values()))
    print(f'Replicate scatter: Kd(490) mean={vals.mean():.3f} 1/m, '
          f'std={vals.std(ddof=1):.3f} ({100*vals.std(ddof=1)/vals.mean():.1f}%)')
    print(f'-> 1st optical depth (1/Kd) ~ {1/vals.mean():.1f} m; '
          f'euphotic (4.6/Kd) ~ {4.6/vals.mean():.0f} m')

    # Kd spectrum: which of the 19 channels support a usable fit?
    print('\nKd(lambda) over 5-25 m, per cast (1/m), and usable fraction:')
    print(f'{"nm":>5} {"c001":>7} {"c002":>7} {"c003":>7} {"CV%":>6} {"%pos":>6}')
    dfs = [downcast(load_cast(f)) for f in files]
    waves = sorted(int(c[3:6]) for c in dfs[0].columns
                   if c.startswith('EdZ') and c[3].isdigit())
    for wv in waves:
        row, frac = [], []
        for df in dfs:
            depth = df['LuZDepth (m)']
            edz = df[[c for c in df.columns if c.startswith(f'EdZ{wv}')][0]]
            ed0 = df[[c for c in df.columns if c.startswith(f'Ed0{wv}')][0]]
            ratio = edz / ed0
            ok = (depth > 5) & (depth < 25) & (ratio > 0)
            frac.append(ok.sum() / ((depth > 5) & (depth < 25)).sum())
            row.append(-np.polyfit(depth[ok], np.log(ratio[ok]), 1)[0]
                       if ok.sum() > 50 else np.nan)
        arr = np.array(row)
        cv = 100 * np.nanstd(arr, ddof=1) / np.nanmean(arr)
        print(f'{wv:>5} ' + ' '.join(f'{v:7.3f}' for v in arr) +
              f' {cv:6.1f} {100*np.mean(frac):6.0f}')


def main():
    files = sorted(glob.glob(os.path.join(DATA_DIR, 'SagamiBay_CAST_*.csv')))
    for csv_file in files:
        summarize(csv_file)
    feasibility(files)


if __name__ == '__main__':
    main()
