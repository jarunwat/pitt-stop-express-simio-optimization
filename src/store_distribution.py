"""Input distribution analysis for Pitt-Stop Express customer interarrival times.

Original team statistical-fitting script adapted for reproducible CLI execution:
reads Store1.csv, Store2.csv, and Store3.csv from ../data (or current directory),
evaluates Exponential, Gamma, and Lognormal fits via MLE, Chi-square, Monte Carlo
KS/Anderson-Darling tests, and AIC/BIC, and optionally exports diagnostic plots.
"""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import chisquare, expon, gamma, goodness_of_fit, lognorm

# ======================= CONFIG =======================
STORES = ['Store1', 'Store2', 'Store3']
IQR_K = 1.5
REMOVE_OUTLIERS = False

MAX_REMOVE_FRAC = 0.05
MAX_ROUNDS = None

BINS = 10
ALPHA = 0.05
N_MC = 499
SEED = 42
SHOW_PLOTS = True
# ======================================================

DISTS = {
    'Exponential': (expon, 1),
    'Gamma': (gamma, 2),
    'Lognormal': (lognorm, 2),
}
COLORS = {'Exponential': 'tab:red', 'Gamma': 'tab:green', 'Lognormal': 'tab:orange'}


def resolve_data_dir() -> Path:
    """Locate Store*.csv in ../data relative to src/ or fall back to script folder."""
    repo_data = Path(__file__).resolve().parent.parent / 'data'
    if (repo_data / 'Store1.csv').exists():
        return repo_data
    return Path(__file__).resolve().parent


# ---------------------- helpers ----------------------
def finalize_fig(fig, show_plots=SHOW_PLOTS, save_path=None):
    """Display and/or save a figure, then close when running non-interactively."""
    if save_path is not None:
        save_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(save_path, dpi=220, bbox_inches='tight')
    if show_plots:
        plt.show()
    else:
        plt.close(fig)


def remove_outliers(x, k=IQR_K, max_rounds=MAX_ROUNDS, max_frac=MAX_REMOVE_FRAC):
    """Repeated IQR rule, capped at max_frac of original rows."""
    x = np.asarray(x, dtype=float)
    budget = int(np.floor(max_frac * len(x)))
    rounds = 0
    while (max_rounds is None or rounds < max_rounds) and budget > 0:
        q1, q3 = np.percentile(x, [25, 75])
        iqr = q3 - q1
        low, high = q1 - k * iqr, q3 + k * iqr
        dist_out = np.maximum(low - x, 0) + np.maximum(x - high, 0)
        n_out = int(np.sum(dist_out > 0))
        if n_out == 0:
            break
        if n_out > budget:
            keep = np.ones(len(x), dtype=bool)
            keep[np.argsort(dist_out)[-budget:]] = False
            x = x[keep]
            budget = 0
        else:
            x = x[dist_out == 0]
            budget -= n_out
        rounds += 1
    return x, rounds


def describe_params(name, p):
    if name == 'Exponential':
        return f"mean(scale) = {p[-1]:.4f}, rate = {1 / p[-1]:.4f}"
    if name == 'Gamma':
        return f"shape = {p[0]:.4f}, scale = {p[-1]:.4f}"
    return f"mu = {np.log(p[-1]):.4f}, sigma = {p[0]:.4f}"


def interpret(p, alpha=ALPHA):
    return 'Fail to reject H0' if p > alpha else 'Reject H0'


def binned_counts(A, dist, params, bins=BINS):
    """Observed vs expected counts. Outer bins are open-ended so expected sums to n."""
    obs, edges = np.histogram(A, bins=bins)
    edges = edges.astype(float)
    edges[0], edges[-1] = 0.0, np.inf
    exp = np.diff(dist.cdf(edges, *params)) * len(A)
    return obs, exp


def merge_small_bins(obs, exp, min_exp=5):
    """Merge neighbouring bins so Chi-square expected count >= min_exp."""
    o, e, co, ce = [], [], 0, 0.0
    for oi, ei in zip(obs, exp):
        co += oi
        ce += ei
        if ce >= min_exp:
            o.append(co)
            e.append(ce)
            co, ce = 0, 0.0
    if ce > 0:
        if o:
            o[-1] += co
            e[-1] += ce
        else:
            o.append(co)
            e.append(ce)
    return np.array(o), np.array(e)


def chi_square_test(A, dist, params, n_params):
    obs, exp = binned_counts(A, dist, params)
    obs, exp = merge_small_bins(obs, exp)
    dof = len(obs) - 1 - n_params
    if dof < 1:
        return np.nan, np.nan, dof
    stat, p = chisquare(obs, exp, ddof=n_params)
    return stat, p, dof


def mc_gof(dist, A, statistic):
    """KS / Anderson-Darling with a Monte Carlo p-value accounting for fitted params."""
    kw = dict(known_params={'loc': 0}, statistic=statistic, n_mc_samples=N_MC)
    try:
        res = goodness_of_fit(dist, A, rng=np.random.default_rng(SEED), **kw)
    except TypeError:
        res = goodness_of_fit(dist, A, random_state=SEED, **kw)
    return res.statistic, res.pvalue


# ---------------------- plots ----------------------
def plot_boxplots(raw, A, store, show_plots=SHOW_PLOTS, save_dir=None):
    fig, axes = plt.subplots(1, 2, figsize=(9, 4))
    axes[0].boxplot(raw)
    axes[0].set_title(f'{store}: before (n={len(raw)})')
    axes[1].boxplot(A)
    axes[1].set_title(f'{store}: after (n={len(A)})')
    fig.suptitle('Boxplot for outlier detection')
    fig.tight_layout()
    save_path = save_dir / f'{store.lower()}_boxplot.png' if save_dir else None
    finalize_fig(fig, show_plots, save_path)


def plot_pdf_cdf(A, fits, store, show_plots=SHOW_PLOTS, save_dir=None):
    xs = np.linspace(0, A.max(), 400)
    x_sorted = np.sort(A)
    ecdf = np.arange(1, len(A) + 1) / len(A)

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    axes[0].hist(A, bins=BINS, density=True, alpha=0.4, color='tab:blue', label='Data')
    axes[1].step(x_sorted, ecdf, where='post', color='k', lw=1.5, label='ECDF')
    style = {
        'Exponential': dict(lw=4, ls='-', zorder=2, alpha=0.9),
        'Gamma': dict(lw=2, ls='--', zorder=3),
        'Lognormal': dict(lw=2, ls='-', zorder=2),
    }
    for name, (dist, params) in fits.items():
        axes[0].plot(xs, dist.pdf(xs, *params), color=COLORS[name], label=name, **style[name])
        axes[1].plot(xs, dist.cdf(xs, *params), color=COLORS[name], label=name, **style[name])

    axes[0].set_title(f'{store}: histogram vs fitted PDF')
    axes[0].set_xlabel('IAT (minutes)')
    axes[0].set_ylabel('Density')
    axes[1].set_title(f'{store}: ECDF vs fitted CDF')
    axes[1].set_xlabel('IAT (minutes)')
    axes[1].set_ylabel('$F_n(x)$')
    for ax in axes:
        ax.grid(True, ls='--', alpha=0.4)
        ax.legend()
    fig.tight_layout()
    save_path = save_dir / f'{store.lower()}_pdf_cdf.png' if save_dir else None
    finalize_fig(fig, show_plots, save_path)


def plot_qq(A, fits, store, show_plots=SHOW_PLOTS, save_dir=None):
    x = np.sort(A)
    q = (np.arange(1, len(x) + 1) - 0.5) / len(x)
    fig, axes = plt.subplots(1, len(fits), figsize=(4.5 * len(fits), 4.5))
    for ax, (name, (dist, params)) in zip(np.atleast_1d(axes), fits.items()):
        theo = dist.ppf(q, *params)
        ax.scatter(theo, x, s=6, color=COLORS[name], alpha=0.6)
        lim = [0, max(theo.max(), x.max())]
        ax.plot(lim, lim, 'k--', lw=1)
        ax.set_title(f'{store}: Q-Q {name}')
        ax.set_xlabel('Theoretical quantile')
        ax.set_ylabel('Sample quantile')
        ax.grid(True, ls='--', alpha=0.4)
    fig.tight_layout()
    save_path = save_dir / f'{store.lower()}_qq.png' if save_dir else None
    finalize_fig(fig, show_plots, save_path)


def plot_obs_exp(A, fits, store, show_plots=SHOW_PLOTS, save_dir=None):
    fig, axes = plt.subplots(1, len(fits), figsize=(5 * len(fits), 4), sharey=True)
    for ax, (name, (dist, params)) in zip(np.atleast_1d(axes), fits.items()):
        obs, exp = binned_counts(A, dist, params)
        x = np.arange(len(obs))
        ax.bar(x - 0.2, obs, width=0.4, label='Observed')
        ax.bar(x + 0.2, exp, width=0.4, label='Expected')
        ax.set_title(f'{store}: frequency, {name}')
        ax.set_xlabel('Bin')
        ax.legend()
    fig.tight_layout()
    save_path = save_dir / f'{store.lower()}_obs_exp.png' if save_dir else None
    finalize_fig(fig, show_plots, save_path)


# ---------------------- main analysis ----------------------
def analyse(store, data_dir: Path, show_plots=SHOW_PLOTS, save_dir=None, out_dir=None):
    df = pd.read_csv(data_dir / f'{store}.csv')
    raw = df['IAT'].to_numpy()

    print('=' * 70)
    if REMOVE_OUTLIERS:
        A, rounds = remove_outliers(raw)
        removed = len(raw) - len(A)
        print(f'{store}: removed {removed} of {len(raw)} rows ({removed / len(raw):.1%}) in {rounds} round(s)')
        print(f'  (cap: at most {MAX_REMOVE_FRAC:.0%} of rows removed)')
        plot_boxplots(raw, A, store, show_plots, save_dir)
    else:
        A = raw.copy()
        q1, q3 = np.percentile(raw, [25, 75])
        n_flag = int(np.sum((raw < q1 - IQR_K * (q3 - q1)) | (raw > q3 + IQR_K * (q3 - q1))))
        print(f'{store}: outliers NOT removed. IQR rule would flag {n_flag} of {len(raw)} rows '
              f'({n_flag / len(raw):.1%}), kept as natural tail of the data.')
        if show_plots:
            fig = plt.figure(figsize=(5, 4))
            plt.boxplot(A)
            plt.title(f'{store}: boxplot (all data kept, n={len(A)})')
            finalize_fig(fig, show_plots, None)

    print(f"n = {A.size}  mean = {A.mean():.4f}  std = {A.std(ddof=1):.4f}  "
          f"min = {A.min():.6f}  median = {np.median(A):.4f}  max = {A.max():.4f}")

    fits = {name: (dist, dist.fit(A, floc=0)) for name, (dist, _) in DISTS.items()}
    plot_pdf_cdf(A, fits, store, show_plots, save_dir)
    plot_qq(A, fits, store, show_plots, save_dir)
    plot_obs_exp(A, fits, store, show_plots, save_dir)

    rows = []
    for name, (dist, params) in fits.items():
        k = DISTS[name][1]
        chi, p_chi, dof = chi_square_test(A, dist, params, k)
        ks, p_ks = mc_gof(dist, A, 'ks')
        ad, p_ad = mc_gof(dist, A, 'ad')
        loglik = np.sum(dist.logpdf(A, *params))
        rows.append({
            'Distribution': name,
            'Parameters': describe_params(name, params),
            'Chi2 p': p_chi, 'Chi2 dof': dof,
            'KS stat': ks, 'KS p': p_ks,
            'AD stat': ad, 'AD p': p_ad,
            'AIC': 2 * k - 2 * loglik,
            'BIC': k * np.log(len(A)) - 2 * loglik,
        })
    res = pd.DataFrame(rows).set_index('Distribution')

    for name, r in res.iterrows():
        print('-' * 70)
        print(name, '|', r['Parameters'])
        print(f"  [Chi-square] p = {r['Chi2 p']:.4f} (dof={int(r['Chi2 dof'])}) -> {interpret(r['Chi2 p'])}")
        print(f"  [KS test]    stat = {r['KS stat']:.4f}, p = {r['KS p']:.4f} -> {interpret(r['KS p'])}")
        print(f"  [AD test]    stat = {r['AD stat']:.4f}, p = {r['AD p']:.4f} -> {interpret(r['AD p'])}")

    print('-' * 70)
    print(res[['AIC', 'BIC']].round(2).to_string())
    print(f"Lowest AIC: {res['AIC'].idxmin()}   |   Lowest BIC: {res['BIC'].idxmin()}")
    target_out = out_dir if out_dir is not None else data_dir
    target_out.mkdir(parents=True, exist_ok=True)
    res.to_csv(target_out / f'{store}_fit_results.csv')
    return res


def main():
    parser = argparse.ArgumentParser(description='Fit IAT distributions for Pitt-Stop Express stores.')
    parser.add_argument('--no-show', action='store_true', help='Disable interactive plot windows.')
    parser.add_argument('--save-dir', type=Path, default=None, help='Directory to save diagnostic PNGs.')
    parser.add_argument('--out-dir', type=Path, default=None, help='Directory to save fit result CSVs.')
    args = parser.parse_args()

    data_dir = resolve_data_dir()
    out_dir = args.out_dir or (Path(__file__).resolve().parent.parent / 'outputs')
    show_plots = SHOW_PLOTS and not args.no_show

    for s in STORES:
        analyse(s, data_dir=data_dir, show_plots=show_plots, save_dir=args.save_dir, out_dir=out_dir)


if __name__ == '__main__':
    main()
