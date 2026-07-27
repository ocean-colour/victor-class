""" Figures for the Station M remote-sensing reflectance analysis.

Shared by `reports/rrs_2026.md` and the notebooks, so the two cannot drift.
Each function takes (or computes) the results of `victor_class.rrs.run()` and
returns a matplotlib Figure.
"""

import os

import matplotlib.pyplot as plt
import numpy as np

from victor_class import kd as K
from victor_class import rrs as R
from victor_class.kd_plots import SERIES, STYLES, INK, MUTED, style

SHOWCASE = [443, 490, 555, 665]


def fig_rrs_spectrum(res=None):
    """The Rrs spectrum, with the fluorescence peak called out."""
    res = res or R.run()
    s = res['spectrum'].sort_values('wavelength')
    good = s[s.usable & ~s.red_caveat]
    red = s[s.usable & s.red_caveat]
    dead = s[~s.usable]

    fig, ax = plt.subplots(figsize=(7.4, 4.6))
    ax.errorbar(good['wavelength'], good['rrs'], yerr=good['sd_rep'],
                fmt='o-', color=SERIES[0], lw=1.7, ms=5.5, capsize=3,
                label='R$_{rs}$ (blue-green, retrieved)')
    ax.errorbar(red['wavelength'], red['rrs'], yerr=red['sd_rep'],
                fmt='s--', color=SERIES[1], lw=1.4, ms=5, capsize=3,
                label='red (inelastic caveat, see text)')
    ax.plot(dead['wavelength'], dead['rrs'], 'x', color=MUTED, ms=8, mew=1.8,
            label='no retrievable signal / dropped')

    flh = R.fluorescence_line_height(s)
    ax.annotate('', xy=(683, flh['rrs_683']), xytext=(683, flh['baseline']),
                arrowprops=dict(arrowstyle='<->', color=SERIES[3], lw=1.5))
    ax.plot([665, 710], [flh['rrs_665'], flh['rrs_710']], ':',
            color=SERIES[3], lw=1.2)
    ax.annotate(f'chlorophyll fluorescence\nline height '
                f'{flh["flh"]*1000:.2f}$\\times10^{{-3}}$ sr$^{{-1}}$',
                xy=(683, flh['rrs_683']), xytext=(600, 0.0052),
                fontsize=7.5, color=SERIES[3],
                arrowprops=dict(arrowstyle='-', color=SERIES[3], lw=0.8))

    ax.set_xlabel('wavelength (nm)')
    ax.set_ylabel('R$_{rs}$ (sr$^{-1}$)')
    ax.set_title('Remote-sensing reflectance, Station M (Manazuru)\n'
                 f'{R.FIT_TOP:.0f}-{R.FIT_BOT:.0f} m extrapolation; '
                 '3-cast mean, bars are replicate SD', fontsize=9)
    ax.legend(fontsize=8, loc='upper right')
    fig.tight_layout()
    return fig


def fig_lu_profiles(res=None):
    """The extrapolation itself: what the fit sees and how far it reaches."""
    fig, axes = plt.subplots(1, len(SHOWCASE), figsize=(10.4, 4.3),
                             sharey=True)
    files = K.cast_files()
    for ax, wv in zip(axes, SHOWCASE):
        for i, f in enumerate(files):
            df = K.load_downcast(f)
            use = df[df['tilt'] <= R.TILT_FLAG]
            ratio = K.channel(use, 'LuZ', wv) / K.channel(use, 'Ed0', wv)
            ax.plot(ratio, use['depth'], STYLES[i], color=SERIES[i], lw=1.0,
                    alpha=0.85,
                    label=f'cast {os.path.basename(f).split("_")[2]}')
            m = (use['depth'] >= R.FIT_TOP) & (use['depth'] < R.FIT_BOT)
            lu0, klu, _, _ = R.fit_lu0(use['depth'][m], ratio[m])
            zz = np.linspace(0, R.FIT_BOT + 4, 40)
            ax.plot(lu0 * np.exp(-klu * zz), zz, color=INK, lw=0.9, ls=':')
            ax.plot([lu0], [0], 'o', color=INK, ms=4)
        ax.axhspan(R.FIT_TOP, R.FIT_BOT, color=SERIES[2], alpha=0.13, lw=0)
        ax.set_xscale('log')
        ax.set_xlabel('LuZ / Ed0  (sr$^{-1}$)')
        ax.set_title(f'{wv} nm', fontsize=9)
        ax.set_ylim(20, -1)
    axes[0].set_ylabel('depth (m)')
    axes[0].legend(loc='lower left', fontsize=7.5)
    axes[0].text(0.05, 0.14, 'fit layer', transform=axes[0].transAxes,
                 fontsize=7, color=MUTED)
    fig.suptitle('Upwelling radiance and its extrapolation to the surface '
                 '(dotted); filled circle = Lu(0$^-$)', fontsize=9, y=0.99)
    fig.tight_layout()
    return fig


def fig_layer_sensitivity(sens=None):
    """The dominant uncertainty: Rrs against the choice of fit layer."""
    sens = sens if sens is not None else R.layer_sensitivity()
    order = [f'{a}-{b} m' for a, b in R.SENSITIVITY_LAYERS]

    fig, ax = plt.subplots(figsize=(7.0, 4.3))
    x = np.arange(len(order))
    for i, wv in enumerate(SHOWCASE[:3]):
        sub = sens[sens.wavelength == wv].set_index('layer').reindex(order)
        ax.plot(x, sub['rrs'], 'o' + STYLES[i], color=SERIES[i], lw=1.6,
                ms=5.5, label=f'{wv} nm')
    ax.axvline(0, color=SERIES[2], lw=1.2, ls='--')
    ax.text(0.06, 0.94, 'adopted', transform=ax.transAxes, fontsize=8,
            color=SERIES[2], va='top')
    ax.set_xticks(x)
    ax.set_xticklabels(order, fontsize=8)
    ax.set_xlabel('extrapolation fit layer')
    ax.set_ylabel('R$_{rs}$ (sr$^{-1}$)')
    ax.set_yscale('log')
    ax.set_title('R$_{rs}$ depends on the fit layer by a factor of ~4 —\n'
                 'the dominant uncertainty, and larger than anything '
                 'instrumental', fontsize=9)
    ax.legend(fontsize=8)
    fig.tight_layout()
    return fig


def fig_klu_kd(_=None):
    """KLu/Kd over matched layers: where inelastic sources show up."""
    shallow = R.klu_vs_kd(R.FIT_TOP, R.FIT_BOT)
    deep = R.klu_vs_kd(5, 15)

    fig, ax = plt.subplots(figsize=(7.0, 4.3))
    ax.plot(shallow['wavelength'], shallow['ratio'], 'o-', color=SERIES[0],
            lw=1.6, ms=5, label=f'{R.FIT_TOP:.0f}-{R.FIT_BOT:.0f} m '
                                '(the Rrs fit layer)')
    ax.plot(deep['wavelength'], deep['ratio'], 's--', color=SERIES[1],
            lw=1.4, ms=4.5, label='5-15 m (deeper)')
    ax.axhline(1.0, color=MUTED, lw=1.0)
    ax.axhspan(0, 0.7, color=SERIES[3], alpha=0.10, lw=0)
    ax.text(330, 0.42, 'K$_{Lu}$ well below K$_d$:\nlight generated in situ',
            fontsize=7.5, color=SERIES[3])
    ax.set_xlabel('wavelength (nm)')
    ax.set_ylabel('K$_{Lu}$ / K$_d$')
    ax.set_ylim(0.2, 2.0)
    ax.set_title('Inelastic sources appear at depth in the red, not in the\n'
                 'shallow layer used for R$_{rs}$', fontsize=9)
    ax.legend(fontsize=8, loc='upper left')
    fig.tight_layout()
    return fig


FIGURES = {
    'rrs_spectrum': fig_rrs_spectrum,
    'rrs_lu_profiles': fig_lu_profiles,
    'rrs_sensitivity': fig_layer_sensitivity,
    'rrs_klu_kd': fig_klu_kd,
}


def main():
    style()
    out_dir = os.path.join(os.path.dirname(__file__), '..', 'reports', 'figs')
    os.makedirs(out_dir, exist_ok=True)
    res = R.run()
    for name, fn in FIGURES.items():
        fig = fn(res) if name != 'rrs_sensitivity' else fn()
        path = os.path.join(out_dir, f'{name}.png')
        fig.savefig(path, bbox_inches='tight')
        plt.close(fig)
        print(f'wrote {os.path.normpath(path)}')


if __name__ == '__main__':
    main()
