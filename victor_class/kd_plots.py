""" Figures for the Station M attenuation-coefficient analysis.

Shared by `reports/` and the notebooks in `notebooks/`, so the report and the
notebooks cannot drift apart. Every function takes the results dict from
`victor_class.kd.run()` and returns a matplotlib Figure.
"""

import os

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np

from victor_class import kd as K

# Categorical hues, assigned in fixed order and never cycled. Line style is
# carried alongside hue as a secondary channel, so the series stay separable
# in grayscale and for colour-vision deficiency.
SERIES = ['#2a78d6', '#eb6834', '#1baf7a', '#e34948']
STYLES = ['-', '--', '-.', ':']
INK, MUTED, GRID = '#0b0b0b', '#898781', '#e1e0d9'

# Wavelengths shown in the multi-series figures: one UV, the blue minimum,
# the green shoulder, and one red.
SHOWCASE = [380, 443, 490, 555]


def style():
    mpl.rcParams.update({
        'figure.dpi': 130, 'savefig.dpi': 130,
        'font.size': 9, 'axes.titlesize': 10, 'axes.labelsize': 9,
        'axes.edgecolor': '#c3c2b7', 'axes.labelcolor': INK,
        'text.color': INK, 'xtick.color': MUTED, 'ytick.color': MUTED,
        'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': 0.6,
        'axes.spines.top': False, 'axes.spines.right': False,
        'legend.frameon': False, 'figure.facecolor': 'white',
        'axes.prop_cycle': mpl.cycler(color=SERIES),
    })


def fig_profiles(res):
    """Normalized irradiance profiles: the raw material of every Kd fit."""
    fig, axes = plt.subplots(1, len(SHOWCASE), figsize=(10, 4.2), sharey=True)
    for ax, wv in zip(axes, SHOWCASE):
        for i, f in enumerate(K.cast_files()):
            df = K.load_downcast(f)
            ratio = K.channel(df, 'EdZ', wv) / K.channel(df, 'Ed0', wv)
            ax.plot(ratio, df['depth'], STYLES[i], color=SERIES[i],
                    lw=1.2, label=f'cast {os.path.basename(f).split("_")[2]}')
        zc = res['spectrum'].set_index('wavelength').loc[wv, 'z_bot']
        ax.axhspan(0, K.SURFACE_EXCLUDE, color=MUTED, alpha=0.13, lw=0)
        ax.axhline(zc, color=MUTED, lw=1.0, ls=':')
        ax.set_xscale('log')
        ax.set_title(f'{wv} nm')
        ax.set_xlabel('EdZ / Ed0')
    axes[0].set_ylabel('depth (m)')
    axes[0].invert_yaxis()
    axes[0].legend(loc='lower left')
    axes[0].text(0.04, 0.965, 'excluded', transform=axes[0].transAxes,
                 fontsize=7, color=MUTED, va='top')
    axes[-1].text(0.96, 0.03, 'dotted line = noise-floor cutoff',
                  transform=axes[-1].transAxes, fontsize=7, color=MUTED,
                  ha='right')
    fig.suptitle('Ed0-normalized downwelling irradiance, down-cast only',
                 y=0.99, fontsize=10)
    fig.tight_layout()
    return fig


def fig_kd_profile(res):
    """Kd(z): the primary product. Shows the factor-3 near-surface gradient."""
    prof = res['profile']
    fig, ax = plt.subplots(figsize=(5.6, 5.2))
    for i, wv in enumerate(SHOWCASE):
        p = prof[(prof.wavelength == wv) & prof.kd.notna()].sort_values('z_mid')
        ax.errorbar(p['kd'], p['z_mid'], xerr=p['sd_rep'],
                    fmt='o' + STYLES[i], color=SERIES[i], lw=1.4, ms=5,
                    capsize=2.5, elinewidth=1.0, label=f'{wv} nm')
        # Stagger the direct labels; unstaggered they collide at the top bin.
        ax.annotate(f'{wv} nm', (p['kd'].iloc[0], p['z_mid'].iloc[0]),
                    textcoords='offset points', xytext=(7, -4 - 11 * i),
                    color=SERIES[i], fontsize=8)
    ax.invert_yaxis()
    ax.set_xlabel('K$_d$ (m$^{-1}$)')
    ax.set_ylabel('depth (m)')
    ax.set_title(f'Depth-resolved K$_d$, {K.BIN_WIDTH:.0f} m bins\n'
                 '3-cast mean; bars are the replicate standard deviation',
                 fontsize=9)
    ax.legend(loc='lower right')
    fig.tight_layout()
    return fig


def fig_kd_spectrum(res):
    """Kd(lambda) against the pure-water floor that decides retrievability."""
    s = res['spectrum'].sort_values('wavelength')
    ok, bad = s[s.retrievable], s[~s.retrievable]

    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    ax.plot(s['wavelength'], s['a_water'], color=MUTED, lw=1.2, ls='--',
            label='pure-water absorption $a_w$ (physical floor)')
    ax.errorbar(ok['wavelength'], ok['kd'], yerr=ok['sd_rep'],
                fmt='o-', color=SERIES[0], lw=1.6, ms=5, capsize=3,
                label=f'K$_d$, 5 m to per-channel cutoff')
    ax.errorbar(ok['wavelength'], ok['kd_common'], yerr=ok['sd_rep_common'],
                fmt='s--', color=SERIES[1], lw=1.3, ms=4, capsize=3,
                alpha=0.9, label=f'K$_d$, common 5-{K.COMMON_BOTTOM:.0f} m layer')
    ax.plot(bad['wavelength'], bad['kd'], 'x', color=SERIES[3], ms=9, mew=2,
            label='not retrievable (below $a_w$)')
    for _, r in bad.iterrows():
        ax.annotate(f'{int(r.wavelength)}', (r.wavelength, r.kd),
                    textcoords='offset points', xytext=(0, -14),
                    ha='center', fontsize=7, color=SERIES[3])
    ax.set_yscale('log')
    ax.set_xlabel('wavelength (nm)')
    ax.set_ylabel('K$_d$ (m$^{-1}$)')
    ax.set_title('Diffuse attenuation spectrum, Station M (Manazuru)\n'
                 '3-cast mean; bars are the replicate standard deviation',
                 fontsize=9)
    ax.legend(loc='upper center', fontsize=8)
    fig.tight_layout()
    return fig


def fig_qc_tilt(res):
    """Where the package tilt lives, and what the 10 deg flag actually costs."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.2, 4.0))
    for i, f in enumerate(K.cast_files()):
        df = K.load_downcast(f)
        name = os.path.basename(f).split('_')[2]
        ax1.plot(df['tilt'], df['depth'], STYLES[i], color=SERIES[i], lw=0.9,
                 alpha=0.85, label=f'cast {name}')
        ax2.hist(df['tilt'], bins=np.arange(0, 30, 1.0), histtype='step',
                 lw=1.4, color=SERIES[i], label=f'cast {name}')
    for ax in (ax1, ax2):
        ax.axvline(5, color=MUTED, ls=':', lw=1.0)
        ax.axvline(K.TILT_FLAG, color=SERIES[3], ls='--', lw=1.2)
    ax1.invert_yaxis()
    ax1.set_xlabel('tilt (deg)')
    ax1.set_ylabel('depth (m)')
    ax1.set_title('Tilt against depth', fontsize=9)
    ax1.legend(loc='lower right')
    ax2.set_xlabel('tilt (deg)')
    ax2.set_ylabel('samples')
    ax2.set_title(f'Distribution; dotted 5$\\degree$, '
                  f'dashed {K.TILT_FLAG:.0f}$\\degree$ flag', fontsize=9)
    fig.tight_layout()
    return fig


def fig_qc_floor(res):
    """The two noise-floor behaviours, and why the cutoff is a decay test."""
    df = K.load_downcast(K.cast_files()[0])
    fig, axes = plt.subplots(1, 3, figsize=(9.6, 4.0), sharey=True)
    for ax, wv in zip(axes, (490, 665, 780)):
        edz = K.channel(df, 'EdZ', wv)
        ax.plot(edz, df['depth'], color=SERIES[0], lw=1.2, label='EdZ')
        ax.plot(-edz, df['depth'], color=SERIES[3], lw=1.0, alpha=0.8,
                label='negative EdZ')
        zc = K.noise_cutoff(df, wv)
        ax.axhline(zc, color=MUTED, ls=':', lw=1.2)
        ax.text(0.05, zc - 0.8, f'cutoff {zc:.0f} m', transform=
                ax.get_yaxis_transform(), fontsize=7, color=MUTED)
        ax.set_xscale('log')
        # Bound the axis by the floor amplitude; otherwise the mirrored
        # negative trace at 780 nm stretches the decade range to 1e-13.
        hi = float(edz.max()) * 2
        ax.set_xlim(max(float(np.percentile(np.abs(edz), 2)), hi / 1e7), hi)
        ax.set_xlabel('EdZ  ($\\mu$W cm$^{-2}$ nm$^{-1}$)')
        ax.set_title(f'{wv} nm', fontsize=9)
    axes[0].invert_yaxis()
    axes[0].set_ylabel('depth (m)')
    axes[2].legend(loc='lower right', fontsize=8)
    fig.suptitle('Two floor behaviours: 490 nm never reaches it; 665 nm '
                 'plateaus positive; 780 nm crosses zero', fontsize=9, y=0.99)
    fig.tight_layout()
    return fig


def fig_replicates(res):
    """Cast-to-cast repeatability: the monotonic 001 -> 003 drift."""
    per = res['per_cast_spectrum']
    mean = res['spectrum'].set_index('wavelength')
    keep = mean[mean.retrievable].index

    fig, ax = plt.subplots(figsize=(6.6, 4.0))
    for i, name in enumerate(sorted(per['cast'].unique())):
        p = per[(per.cast == name) & per.wavelength.isin(keep)]
        p = p.sort_values('wavelength')
        rel = 100 * (p['kd'].values / mean.loc[p.wavelength, 'kd'].values - 1)
        ax.plot(p['wavelength'], rel, 'o' + STYLES[i], color=SERIES[i],
                lw=1.4, ms=4, label=f'cast {name}')
    ax.axhline(0, color=MUTED, lw=1.0)
    ax.set_xlabel('wavelength (nm)')
    ax.set_ylabel('deviation from 3-cast mean (%)')
    ax.set_title('Replicate repeatability: K$_d$ rises monotonically\n'
                 'from cast 001 to 003 at nearly every wavelength',
                 fontsize=9)
    ax.legend(loc='upper right')
    fig.tight_layout()
    return fig


def fig_literature(res):
    """This retrieval against the published Station M measurements."""
    from victor_class import literature as L

    tab, _ = L.comparison_table(res)
    eu, (zeu, zsd) = L.euphotic_comparison(res)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 4.3))

    # --- UV: our Kd vs the Kd implied by published 1% depths
    t = tab.sort_values('wavelength')
    lo = (t['lit_kd'] - t['lit_kd_lo']).values
    hi = (t['lit_kd_hi'] - t['lit_kd']).values
    ax1.errorbar(t['wavelength'], t['lit_kd'], yerr=[lo, hi],
                 fmt='s', color=MUTED, ms=6, capsize=4, lw=1.3,
                 label='published 1% depths (seasonal mean $\\pm$ SD)')
    ok = t[np.isfinite(t['ours_kd'])]
    ax1.plot(ok['wavelength'], ok['ours_kd'], 'o-', color=SERIES[0], ms=6,
             lw=1.6, label='this study, 5 m to cutoff')
    ax1.plot(ok['wavelength'], ok['ours_kd_5_15'], 's--', color=SERIES[1],
             ms=5, lw=1.3, label='this study, 5-15 m')
    ax1.set_yscale('log')
    ax1.set_xlabel('wavelength (nm)')
    ax1.set_ylabel('K$_d$ (m$^{-1}$)')
    ax1.set_title('Ultraviolet: every channel falls inside\n'
                  'the published seasonal range', fontsize=9)
    ax1.legend(fontsize=7.5, loc='upper right')

    # --- Euphotic depth, by which Kd(490) you use
    labels = list(eu['basis'])
    vals = list(eu['z_eu_m'])
    colors = [SERIES[1], SERIES[0], SERIES[2], MUTED]
    y = np.arange(len(labels))
    ax2.barh(y, vals, color=colors, height=0.6)
    ax2.axvspan(zeu - zsd, zeu + zsd, color=MUTED, alpha=0.18, lw=0)
    ax2.axvline(zeu, color=MUTED, lw=1.4, ls='--')
    for yi, v in zip(y, vals):
        ax2.text(v + 1.2, yi, f'{v:.0f} m', va='center', fontsize=8,
                 color=INK)
    ax2.set_yticks(y)
    ax2.set_yticklabels([s.replace(' (Kuwahara, PAR)', '\n(Kuwahara, PAR)')
                         for s in labels], fontsize=8)
    ax2.invert_yaxis()
    ax2.set_xlabel('euphotic depth 4.6/K$_d$ (m)')
    ax2.set_xlim(0, 80)
    ax2.set_title('Euphotic depth depends on which K$_d$(z) you use;\n'
                  'the deep-layer value matches the published 62 m',
                  fontsize=9)
    ax2.grid(axis='y', visible=False)
    fig.tight_layout()
    return fig


FIGURES = {
    'profiles': fig_profiles,
    'literature': fig_literature,
    'kd_profile': fig_kd_profile,
    'kd_spectrum': fig_kd_spectrum,
    'qc_tilt': fig_qc_tilt,
    'qc_floor': fig_qc_floor,
    'replicates': fig_replicates,
}


def main():
    style()
    out_dir = os.path.join(os.path.dirname(__file__), '..', 'reports', 'figs')
    os.makedirs(out_dir, exist_ok=True)
    res = K.run()
    for name, fn in FIGURES.items():
        fig = fn(res)
        path = os.path.join(out_dir, f'{name}.png')
        fig.savefig(path, bbox_inches='tight')
        plt.close(fig)
        print(f'wrote {os.path.normpath(path)}')


if __name__ == '__main__':
    main()
