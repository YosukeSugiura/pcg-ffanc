"""Empirical CDF of the paired difference in NR_early between the ablations and the proposed method (Rule 17c M1).

Runs: E-A and E-SW, seeds 1000-1039, with a primary-path change, i.e. scenario not 'S8 stationary' (840 runs per line).
Four lines: 'Without shrinkage' and 'Single block' (Rule 17b records, results/r17b/abl_a.jsonl, abl_b.jsonl);
'Fixed ridge (leading taps)' (Rule 17c records, method abl_anchor_ridge) and 'Fixed ridge (all taps)'
(Rule 17d full-ridge records, method abl_anchor_ridge_full). Each variant is paired with the 'proposed' row of the
same record (same set, cell, seed). The 17c and 17d records are read from git objects (GIT_SOURCES below), not copied.
No simulation is run.
Difference in early attenuation, A_e = -NR_early (dB), = A_e(proposed) - A_e(variant) per run: positive = the proposed
method is better (the variant leaves more residual). Numerically this equals NR_early(variant) - NR_early(proposed).
Runs where either the variant or the proposed method fails are excluded (none in the current records).

Usage: python paper/v4/figs/make_fig_shrink_dist.py [R17B_DIR]
  R17B_DIR defaults to results/r17b of the repository (abl_a.jsonl, abl_b.jsonl).
  The Rule 17c/17d records are read from results/r17c and results/r17d/full_ridge (copies of the commits named below).
Outputs (next to this script)
  fig_shrink_dist.pdf    ECDF of the four differences
  fig_shrink_dist.json   n, median, 5th and 95th percentile, shares, max, min per variant, and the source commits
"""
import json
import pathlib
import subprocess
import sys

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

OUT = pathlib.Path(__file__).resolve().parent
MM = 1 / 25.4
ANALYSIS_REPO = pathlib.Path(__file__).resolve().parents[3]
DEFAULT_R17B_DIR = ANALYSIS_REPO / 'results' / 'r17b'
R17B_FILES = ('abl_a.jsonl', 'abl_b.jsonl')
# Rule 17c records: local branch r17c/anchored-ridge (commit 8a4a3b3f); origin/r17c/anchored-ridge (83a26e2f)
# does not contain these files. Rule 17d records: origin/r17d-out/full-ridge (commit 3fa71351).
GIT_SOURCES = {
    'r17c': dict(commit='8a4a3b3f00669dc3257547a2a1f9b780dbefe447',
                 paths=('results/r17c/eval_1000_1019.jsonl', 'results/r17c/eval_1020_1039.jsonl')),
    'r17d': dict(commit='3fa713511f1c0a382ceddcb2471f401e366478c0',
                 paths=('results/r17d/full_ridge/eval_1000_1039.jsonl',)),
}
# key: (label, source, line style). The first two lines are unchanged from the earlier figure.
VARIANTS = {
    'abl_no_shrink': ('Without shrinkage', 'r17b', dict(color='#1f4e9c', ls='-')),
    'abl_single_block': ('Single block', 'r17b', dict(color='#c0504d', ls=(0, (6, 1.5, 1, 1.5)))),
    'abl_anchor_ridge': ('Fixed ridge (leading taps)', 'r17c', dict(color='#2e7d32', ls=(0, (4, 1.5)))),
    'abl_anchor_ridge_full': ('Fixed ridge (all taps)', 'r17d', dict(color='#8c6d00', ls=(0, (1, 1.2)))),
}
N_EXPECTED = 840
PROPOSED = 'proposed'
STYLE = {'font.family': 'serif', 'font.serif': ['STIXGeneral', 'DejaVu Serif'], 'mathtext.fontset': 'stix',
         'font.size': 8.5, 'axes.labelsize': 8.5, 'xtick.labelsize': 8, 'ytick.labelsize': 8, 'legend.fontsize': 8,
         'pdf.fonttype': 42, 'axes.linewidth': .6, 'xtick.major.width': .6, 'ytick.major.width': .6,
         'xtick.minor.width': .45, 'ytick.minor.width': .45, 'xtick.direction': 'out', 'ytick.direction': 'out',
         'savefig.facecolor': 'white'}
plt.rcParams.update(STYLE)


def lines_r17b(res_dir):
    for fn in R17B_FILES:
        yield from (res_dir / fn).read_text().splitlines()


def lines_git(source):
    for path in GIT_SOURCES[source]['paths']:
        yield from (ANALYSIS_REPO / path).read_text().splitlines()


def paired(lines, variant):
    """Paired differences of one variant over the non-S8 runs, and the count of excluded runs."""
    diffs, excluded, seen = [], 0, set()
    for line in lines:
        d = json.loads(line)
        if d['cell'][2].startswith('S8'):
            continue
        key = (d['cell'][0], d['cell'][1], d['cell'][2], d['seed'])
        if key in seen:
            raise SystemExit(f'duplicate run {key}')
        seen.add(key)
        recs = {r['method']: r for r in d['records']}
        prop, var = recs[PROPOSED], recs[variant]
        if var['fail'] or prop['fail']:
            excluded += 1
            continue
        diffs.append((-prop['A1']) - (-var['A1']))   # A_e(proposed) - A_e(variant), A_e = -NR_early
    return np.asarray(diffs, dtype=float), excluded


def summarize(x):
    return {
        'n': int(x.size),
        'median': float(np.median(x)),
        'p5': float(np.percentile(x, 5)),
        'p95': float(np.percentile(x, 95)),
        'share_proposed_better_1dB': float(np.mean(x > 1.0)),
        'share_variant_better_0p5dB': float(np.mean(x < -0.5)),
        'max': float(np.max(x)),
        'min': float(np.min(x)),
    }


def fig(diffs):
    """Share of runs in which the difference (proposed minus variant) exceeds a value, log scale."""
    fig, ax = plt.subplots(figsize=(3.5, 2.6))
    for v, (label, _, style) in VARIANTS.items():
        x = np.sort(np.asarray(diffs[v]))
        n = x.size
        x = x[x > 0]
        y = (np.arange(x.size, 0, -1)) / n          # share of runs with a difference >= x
        xs = np.concatenate(([0.0], x)); ys = np.concatenate(([x.size / n], y))
        ax.step(xs, ys, where='post', label=label, lw=1.2, **style)
    ax.set_yscale('log')
    ax.axvline(1.0, color='#555555', lw=.7, ls='-', zorder=0)   # 1 dB, the threshold of the text
    ax.set_xlabel(r'Threshold on $\Delta A_{\rm early}$ [dB]', labelpad=1)
    ax.set_ylabel('Share of runs above the threshold', labelpad=2)
    ax.set_xlim(0, 9.0)
    ax.set_ylim(1e-3, 1.0)
    ax.grid(True, which='major', lw=.3, color='#dddddd')
    ax.legend(loc='upper right', frameon=False, handlelength=3.4, labelspacing=.3)
    fig.tight_layout(pad=0.3)
    fig.savefig(OUT / 'fig_shrink_dist.pdf', bbox_inches='tight', pad_inches=0.04,
                metadata={'Creator': 'make_fig_shrink_dist.py', 'CreationDate': None})
    plt.close(fig)


def main():
    r17b_dir = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_R17B_DIR
    commits = {'r17b': 'results/r17b of the repository'}
    commits.update({k: v['commit'] for k, v in GIT_SOURCES.items()})
    diffs, summaries, excluded = {}, {}, 0
    for v, (label, source, _) in VARIANTS.items():
        lines = lines_r17b(r17b_dir) if source == 'r17b' else lines_git(source)
        diffs[v], ex = paired(lines, v)
        assert diffs[v].size == N_EXPECTED, (v, diffs[v].size)
        excluded += ex
        summaries[v] = dict(label=label, source=source, share_above_4dB=float(np.mean(np.asarray(diffs[v]) > 4.0)), **summarize(diffs[v]))
    result = {
        'definition': 'A_e(proposed) - A_e(variant) with A_e = -NR_early [dB], per run, scenario not S8 stationary, E-A and E-SW seeds 1000-1039; positive favors the proposed method',
        'excluded_failed_runs': excluded,
        'source_commits': commits,
        'variants': summaries,
    }
    (OUT / 'fig_shrink_dist.json').write_text(json.dumps(result, indent=1) + '\n')
    fig(diffs)
    print(json.dumps(result, indent=1))


if __name__ == '__main__':
    main()
