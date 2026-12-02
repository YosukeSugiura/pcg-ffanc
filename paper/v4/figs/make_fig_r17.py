"""Data figures 4 and 5 of manuscript v4 from the Rule 17 records (seeds 1000-1039).

Figure 3 (T_r against the operation count) is not part of the manuscript. Its function fig3() is kept and is not
called by main(); its output files are not in the submission folder.

Usage: python paper/v4/figs/make_fig_r17.py   (from any directory; no simulation is run)
Switch RESULTS below: 'r17d' (Rule 17d re-evaluation: the 8 retuned methods are read from results/r17d/eval) or
'r17' (Rule 17; reproduces the committed figure data exactly).

Sources
  results/r17d/eval/summary.json (RESULTS = 'r17d') or results/r17/summary.json (RESULTS = 'r17')
                                                recovery (T_r, common level), costs, detections, sweeps
  results/r17/shards/{E-A,E-SW,E-SP,E-B,E-C,E-MM}/part-*-of-8.jsonl   per-run records (A1, fail, tp, up)
  results/r17d/eval/{E-A,E-SW,E-SP,E-B,E-C,E-MM}/part*.jsonl         per-run records of the retuned methods (RESULTS = 'r17d')
  results/r17d/tune/selected.json                the retuned methods (_changed_methods)
Outputs (next to this script)
  fig3_tracking_cost.pdf + fig3_data.csv   median T_r (common level) vs mean total operations per hop
  fig4_sweeps.pdf        + fig4_sweeps_data.csv, fig4_detections.csv   early attenuation A1 = -NR_early vs displacement / speed (Room A)
  fig5_timeline.pdf      + fig5_timeline_data.csv   median attenuation over the seeds around the change (eight panels, Supplement)
  fig5_timeline_main.pdf                            the four panels of Rooms A and C (main text)
  fig_r17_values.json    numbers quoted in the captions
"""
import csv
import glob
import json
import math
import pathlib
import statistics
from collections import defaultdict

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.colors import Normalize
from matplotlib.ticker import FixedLocator, FixedFormatter, LogLocator, LogFormatterMathtext, NullLocator, NullFormatter

OUT = pathlib.Path(__file__).resolve().parent
ROOT = OUT.parent.parent.parent
RESULTS = 'r17d'   # 'r17d' or 'r17' (see the docstring)
R17 = ROOT / 'results' / 'r17'
R17D = ROOT / 'results' / 'r17d'
SUMMARY = (R17D / 'eval' if RESULTS == 'r17d' else R17) / 'summary.json'
RETUNED = json.loads((R17D / 'tune' / 'selected.json').read_text())['_changed_methods'] if RESULTS == 'r17d' else []
MM = 1 / 25.4
SEEDS = list(range(1000, 1040))
HOP = 0.016          # 128 samples at 8 kHz
CHANGE = 63          # first hop of the A1 range (Rule 16 §1.2; experiments/revision17_summary.py)

FD = ['FD-FxNLMS', 'MFBLMS', 'convex FD-FxNLMS', 'FDKF', 'D1 FD-FxNLMS + det', 'D2 switching FD-FxNLMS + det', 'D3 FDKF + det']
RLS = ['RLS', 'VFF-RLS', 'RLS + CUSUM']
L2 = ['RLS + det', 'SFTF-H + det']
ROWS = ['proposed'] + FD + RLS + L2
NAME = {'proposed': 'Proposed', 'convex FD-FxNLMS': 'Convex FD-FxNLMS', 'D1 FD-FxNLMS + det': 'FD-FxNLMS+det',
        'D2 switching FD-FxNLMS + det': 'S-FD-FxNLMS+det', 'D3 FDKF + det': 'FDKF+det',
        'RLS + CUSUM': 'RLS+CUSUM', 'RLS + det': 'RLS+det', 'SFTF-H + det': 'SFTF-H+det'}
NOISES = [('ar1', 'AR(1) noise'), ('harmonic', 'harmonic noise')]
SET_ROOM = {'E-A': 'A', 'E-SW': 'A', 'E-SP': 'A', 'E-B': 'B', 'E-C': 'C', 'E-MM': 'M_MM', 'E-SE': 'E-SE'}

# Sweep points (Rule 17 §2: 10 cm, 30 cm from E-A S1, S2; 0.5 m/s from E-A S5).
DIST = {('E-SW', 'E-SW 02cm'): 2., ('E-SW', 'E-SW 05cm'): 5., ('E-A', 'S1 src 10cm'): 10., ('E-SW', 'E-SW 20cm'): 20.,
        ('E-A', 'S2 src 30cm'): 30., ('E-SW', 'E-SW 60cm'): 60.}
SPEED = {('E-SP', 'E-SP 0.125mps'): .125, ('E-SP', 'E-SP 0.25mps'): .25, ('E-A', 'S5 src 30cm cont'): .5,
         ('E-SP', 'E-SP 1mps'): 1.}
# Figure 5: the 30 cm source move (S2) in each room and, for the measured paths, MM-30. Rule fixed before the
# curves were drawn: among the E-MM cells with a single abrupt change at 1.0 s (MM-5, MM-10, MM-30; MM-stair has
# six steps), take the one whose displacement equals that of S2 (30 cm).
TIMELINE_CELLS = [('E-A', 'S2 src 30cm'), ('E-B', 'S2 src 30cm'), ('E-C', 'S2 src 30cm'), ('E-MM', 'MM-30')]
TIMELINE_LABEL = {'E-A': 'Room A', 'E-B': 'Room B', 'E-C': 'Room C', 'E-MM': 'measured paths'}

STYLE = {'font.family': 'serif', 'font.serif': ['STIXGeneral', 'DejaVu Serif'], 'mathtext.fontset': 'stix',
         'font.size': 9.3, 'axes.labelsize': 9.3, 'xtick.labelsize': 8.8, 'ytick.labelsize': 8.8, 'legend.fontsize': 8.8,   # x0.918 in print (175 mm -> text width)
         'pdf.fonttype': 42, 'axes.linewidth': .6, 'xtick.major.width': .6, 'ytick.major.width': .6,
         'xtick.minor.width': .45, 'ytick.minor.width': .45, 'xtick.direction': 'out', 'ytick.direction': 'out',
         'savefig.facecolor': 'white'}
plt.rcParams.update(STYLE)
VALUES = {}
C_REF, C_RLS, C_FD = '#0072B2', '#D55E00', '#009E73'   # Okabe-Ito blue, vermillion, bluish green


def nm(m):
    return NAME.get(m, m)


def q3(values):
    """25th, 50th and 75th percentiles (numpy linear interpolation)."""
    return [float(v) for v in np.percentile(np.asarray(values, float), [25, 50, 75])]


def clean_axes(ax):
    for side in ('top', 'right'):
        ax.spines[side].set_visible(False)
    ax.tick_params(length=3, pad=2)


def subcaption(ax, text, y=-0.36):
    ax.text(.5, y, text, transform=ax.transAxes, ha='center', va='top', fontsize=9.3)


# ----------------------------------------------------------------------------------------------- records
def load_records():
    """A1 and failure flag of every run of the sweep cells; tp and up of the timeline cells."""
    wanted = set(DIST) | set(SPEED) | set(TIMELINE_CELLS)
    a1, traces = defaultdict(dict), defaultdict(dict)
    for name in sorted({s for s, _ in wanted}):
        files = sorted(glob.glob(str(R17 / 'shards' / name / 'part-*-of-8.jsonl')))
        if len(files) != 8:
            raise SystemExit(f'{name}: expected 8 shard files, found {len(files)}')
        retuned = []
        if RESULTS == 'r17d':   # the retuned methods come from the Rule 17d records, not from the r17 shards
            retuned = sorted(glob.glob(str(R17D / 'eval' / name / 'part*.jsonl')))
            if len(retuned) != 8:
                raise SystemExit(f'{name}: expected 8 Rule 17d files, found {len(retuned)}')
        for path in files + retuned:
            with open(path) as handle:
                for line in handle:
                    entry = json.loads(line)
                    room, noise, scen = entry['cell'][:3]
                    if (name, scen) not in wanted or room != SET_ROOM[name] or len(entry['cell']) != 3:
                        continue
                    for r in entry['records']:
                        if r['method'] not in ROWS:
                            continue
                        if (path in retuned) != (r['method'] in RETUNED and RESULTS == 'r17d'):
                            continue
                        key = (name, scen, noise, r['method'])
                        if entry['seed'] in a1[key]:
                            raise SystemExit(f'duplicate run {key} {entry["seed"]}')
                        a1[key][entry['seed']] = (float(r['A1']), int(r['fail']))
                        if (name, scen) in TIMELINE_CELLS:
                            traces[key][entry['seed']] = (np.asarray(r['tp'], float), np.asarray(r['up'], float))
    for key, runs in a1.items():
        if sorted(runs) != SEEDS:
            raise SystemExit(f'{key}: seeds incomplete ({len(runs)})')
        for seed, (v, fail) in runs.items():
            if fail and v != 0.0:
                raise SystemExit(f'{key} seed {seed}: failed run with A1 = {v} (Rule 16: 0 dB)')
            if not math.isfinite(v):
                raise SystemExit(f'{key} seed {seed}: non-finite A1')
    return a1, traces


# ----------------------------------------------------------------------------------------------- fig 4
def fig4(a1, summary):
    ref = {(x['set'], x['cell'][2], x['noise'], x['method']): x['A1'] for x in summary['sweeps']}
    det = {(x['set'], x['cell'][1], x['cell'][2]): x['detected'] for x in summary['detections'] if len(x['cell']) == 3}
    rows, data = [], {}
    fails = defaultdict(int)
    for axis, points in (('distance_cm', DIST), ('speed_mps', SPEED)):
        for (name, scen), x in points.items():
            for noise, _ in NOISES:
                for m in ROWS:
                    runs = a1[(name, scen, noise, m)]
                    vals = [runs[s][0] for s in SEEDS]
                    nfail = sum(runs[s][1] for s in SEEDS)
                    fails[m] += nfail
                    q = q3(vals)
                    # Cross-check against the frozen aggregation (results/r17/summary.json "sweeps").
                    sref = ref[('E-SW' if axis == 'distance_cm' else 'E-SP', scen, noise, m)]
                    if not np.allclose(q, sref, atol=1e-9):
                        raise SystemExit(f'quartiles differ from summary.json: {name} {scen} {noise} {m} {q} {sref}')
                    data[(axis, noise, x, m)] = q   # NR quartiles (summary.json convention)
                    rows.append(dict(axis=axis, x=x, noise=noise, source_set=name, cell=scen, method=m,
                                     layer='proposed' if m == 'proposed' else 'FD' if m in FD else 'RLS' if m in RLS else 'L2',
                                     q1=q[0], median=q[1], q3=q[2],
                                     att_q1=-q[2], att_median=-q[1], att_q3=-q[0],   # early attenuation A1 = -NR_early
                                     failed_runs=nfail, runs=len(vals)))
    # Best row of each layer at each point (lowest median A1).
    best = {}
    for (axis, noise, x, m) in list(data):
        for layer, members in (('FD', FD), ('RLS', RLS), ('L2', L2)):
            if m == members[0]:
                b = min(members, key=lambda r: data[(axis, noise, x, r)][1])
                best[(axis, noise, x, layer)] = b
    for r in rows:
        layer = r['layer']
        r['best_of_layer'] = int(layer != 'proposed' and best[(r['axis'], r['noise'], r['x'], layer)] == r['method'])
    write_csv(OUT / 'fig4_sweeps_data.csv', rows)
    drows = []
    for axis, points in (('distance_cm', DIST), ('speed_mps', SPEED)):
        for (name, scen), x in points.items():
            for noise, _ in NOISES:
                drows.append(dict(axis=axis, x=x, noise=noise, source_set=name, cell=scen,
                                  detected=det[(name, noise, scen)], runs=40))
    write_csv(OUT / 'fig4_detections.csv', drows)
    l2diff = max(abs(data[k[:3] + ('RLS + det',)][1] - data[k[:3] + ('SFTF-H + det',)][1]) for k in data if k[3] == 'proposed')
    VALUES['fig4'] = dict(max_abs_median_diff_L2_rows_dB=l2diff, failed_runs_per_row=dict(fails),
                          best_rows={'|'.join(map(str, k)): v for k, v in best.items()})

    # ---- plot
    fig = plt.figure(figsize=(175 * MM, 126 * MM))
    gs = fig.add_gridspec(2, 2, left=.075, right=.985, top=.985, bottom=.255, hspace=.5, wspace=.2)
    # Each group differs in colour (Okabe-Ito), dash pattern and marker, so that the lines stay distinct in grey print.
    styles = [('proposed', 'Proposed', dict(color='black', lw=1.6, ls='-', marker='o', ms=4.4)),
              ('L2', 'Restart baseline, best', dict(color=C_REF, lw=1.2, ls=(0, (5, 2)), marker='s', ms=4.4, mfc='white', mew=1.0)),
              ('RLS', 'RLS method, best', dict(color=C_RLS, lw=1.2, ls=(0, (1, 1.3)), marker='^', ms=4.8, mfc='white', mew=1.0)),
              ('FD', 'Frequency-domain, best', dict(color=C_FD, lw=1.2, ls=(0, (6, 1.5, 1, 1.5)), marker='D', ms=4.0, mfc='white', mew=1.0))]
    letters = iter('abcd')
    for col, (axis, points, xlabel, move) in enumerate((('distance_cm', DIST, 'Displacement [cm]', 'Abrupt move'),
                                                        ('speed_mps', SPEED, 'Speed [m/s]', 'Continuous move'))):
        xs = sorted(points.values())
        for row, (noise, nlabel) in enumerate(NOISES):
            ax = fig.add_subplot(gs[row, col])
            for m in FD + RLS:   # every comparison row, thin and light (attenuation = -NR)
                ax.plot(xs, [-data[(axis, noise, x, m)][1] for x in xs], color='#c4c4c4', lw=.6, zorder=1)
            prop = [data[(axis, noise, x, 'proposed')] for x in xs]
            ax.fill_between(xs, [-p[2] for p in prop], [-p[0] for p in prop], color='#d9d9d9', lw=0, zorder=0)
            for key, _, st in styles:
                if key == 'proposed':
                    y = [-p[1] for p in prop]
                else:
                    y = [-data[(axis, noise, x, best[(axis, noise, x, key)])][1] for x in xs]
                ax.plot(xs, y, zorder=3 if key == 'proposed' else 2, **st)
            ax.set_xscale('log')
            ax.xaxis.set_major_locator(FixedLocator(xs))
            ax.xaxis.set_major_formatter(FixedFormatter([f'{x:g}' for x in xs]))
            ax.xaxis.set_minor_locator(NullLocator())
            ax.set_xlim(xs[0] / 1.15, xs[-1] * 1.15)
            ax.set_ylim(5, 20)   # three medians of single methods (FDKF, MFBLMS; lowest 3.8 dB) lie below the axis
            ax.set_xlabel(xlabel, labelpad=1)
            ax.set_ylabel('Early attenuation [dB]', labelpad=2)
            ax.grid(axis='y', color='#ececec', lw=.5, zorder=-1)
            clean_axes(ax)
            subcaption(ax, f'({next(letters)}) {move}, {nlabel}', y=-.27)
        # detections per point: Table S12 of the Supplement (fig4_detections.csv), not drawn
    handles = [Line2D([], [], **st) for k, _, st in styles]
    labels = [l for _, l, _ in styles]
    handles += [matplotlib.patches.Patch(color='#d9d9d9', lw=0), Line2D([], [], color='#c4c4c4', lw=.6)]
    labels += ['Proposed, interquartile range', 'Single methods']
    fig.legend(handles, labels, loc='lower center', ncol=3, frameon=False, bbox_to_anchor=(.53, .0),
               handlelength=3.6, columnspacing=1.2)
    fig.savefig(OUT / 'fig4_sweeps.pdf', metadata={'Creator': 'make_fig_r17.py', 'CreationDate': None})
    plt.close(fig)


# ----------------------------------------------------------------------------------------------- fig 5
def att_trace(tp, up):
    """Rule 16e (erratum) in attenuation: A(h) = 10 log10(sum up / sum tp) over hops h-3..h (tp: residual, up: primary;
    A = -NR, so the values are positive)."""
    a = np.full(len(tp), np.nan)
    w = np.lib.stride_tricks.sliding_window_view
    a[3:] = 10 * np.log10(w(up, 4).sum(axis=1) / w(tp, 4).sum(axis=1))
    return a


def fig5(a1, traces, summary):
    """Median attenuation A(h) over the 40 seeds; every run is included (a failed run with its recorded tp and up)."""
    ref = {(x['set'], x['cell'][2], x['cell'][1], x['method']): x['quantiles']['A1'][1] for x in summary['method_metrics']}
    shown = []
    for name, scen in TIMELINE_CELLS:
        for noise, nlabel in NOISES:
            med_a1 = {m: q3([a1[(name, scen, noise, m)][s][0] for s in SEEDS])[1] for m in L2}
            for m, v in med_a1.items():   # cross-check against the frozen aggregation
                if abs(v - ref[(name, scen, noise, m)]) > 1e-9:
                    raise SystemExit(f'median A1 differs from summary.json: {name} {scen} {noise} {m}')
            l2 = min(L2, key=lambda m: med_a1[m])
            shown.append((name, scen, noise, nlabel, ['proposed', 'FD-FxNLMS', 'RLS', l2]))
    # Colour and dash pattern distinguish the lines (no markers on time series). The proposed method is drawn last.
    styles = [dict(color='black', lw=1.6, ls='-', zorder=4),
              dict(color=C_FD, lw=1.4, ls=(0, (6, 1.5, 1, 1.5)), zorder=2),
              dict(color=C_RLS, lw=1.5, ls=(0, (1, 1.2)), zorder=2),
              dict(color=C_REF, lw=1.2, ls=(0, (5, 2)), zorder=3)]
    labels = ['Proposed', 'FD-FxNLMS', 'RLS', 'Restart baseline']
    rows = []
    t0, t1 = .5, 3.0
    VIEW = (.8, 1.8)   # plotted time axis: 0.8-1.8 s, change at 1.0 s (the first 0.8 s after the change)
    nfail, l2rows, curves = {}, {}, {}
    for k, (name, scen, noise, nlabel, methods) in enumerate(shown):
        for m in methods:
            runs = traces[(name, scen, noise, m)]
            nfail[f'{name}|{scen}|{noise}|{m}'] = sum(a1[(name, scen, noise, m)][s][1] for s in SEEDS)
            mat = np.vstack([att_trace(*runs[s]) for s in SEEDS])
            if not np.all(np.isfinite(mat[:, 3:])):
                raise SystemExit(f'non-finite attenuation in {name} {scen} {noise} {m}')
            med = np.median(mat, axis=0)
            t = (np.arange(len(med)) + 1) * HOP     # end of the four-hop window
            sel = (t >= t0 - 1e-9) & (t <= t1 + 1e-9)
            curves[(k, m)] = (t[sel], med[sel])
            for h in np.flatnonzero(sel):
                rows.append(dict(set=name, room=SET_ROOM[name], cell=scen, noise=noise, method=m,
                                 shown_as='L2' if m in L2 else m, hop=int(h), t_end_s=round(float(t[h]), 3),
                                 median_attenuation_dB=float(med[h]), runs=len(SEEDS),
                                 failed_runs_included=nfail[f'{name}|{scen}|{noise}|{m}']))
        l2rows[f'{name}|{scen}|{noise}'] = methods[3]
    # Common y range within each column (noise), over the plotted window VIEW.
    ylims = {}
    for col, (noise, _) in enumerate(NOISES):
        vals = np.concatenate([curves[(k, m)][1][(curves[(k, m)][0] >= VIEW[0] - 1e-9) & (curves[(k, m)][0] <= VIEW[1] + 1e-9)]
                               for k, sh in enumerate(shown) if sh[2] == noise for m in sh[4]])
        lo, hi = math.floor(vals.min() / 5) * 5, math.ceil(vals.max() / 5) * 5
        ylims[noise] = (lo, hi)
    def draw(panels, fname, height_mm, bottom):
        """Panels: indices into shown, drawn row by row in two columns (AR(1) noise left, harmonic noise right)."""
        fig = plt.figure(figsize=(175 * MM, height_mm * MM))
        gs = fig.add_gridspec(len(panels) // 2, 2, left=.075, right=.985, top=.99, bottom=bottom, hspace=.62, wspace=.17)
        for i, k in enumerate(panels):
            name, scen, noise, nlabel, methods = shown[k]
            ax = fig.add_subplot(gs[i // 2, i % 2])
            for m, st in zip(methods, styles):
                ax.plot(*curves[(k, m)], **st)
            ax.axvline(1.0, color='#555555', lw=.9, ls='-', zorder=0)
            ax.set_xlim(*VIEW)
            # lower limit just below zero: -1 dB when all curves of the figure stay above it, else -2.5 dB
            lowest = min(curves[(kk, mm)][1][(curves[(kk, mm)][0] >= VIEW[0] - 1e-9) & (curves[(kk, mm)][0] <= VIEW[1] + 1e-9)].min()
                         for kk in panels for mm in shown[kk][4])
            ax.set_ylim(-1.0 if lowest >= -1.0 else -2.5, ylims[noise][1])
            ax.set_yticks(np.arange(0, ylims[noise][1] + 1, 5))
            ax.set_xlabel('Time [s]', labelpad=1)
            ax.set_ylabel('Attenuation [dB]', labelpad=2)
            ax.grid(axis='y', color='#ececec', lw=.5, zorder=-1)
            clean_axes(ax)
            subcaption(ax, f'({chr(97 + i)}) {TIMELINE_LABEL[name]}, {nlabel}', y=-.36)
        handles = [Line2D([], [], **st) for st in styles]
        fig.legend(handles, labels, loc='lower center', ncol=4, frameon=False, bbox_to_anchor=(.53, 0),
                   handlelength=3.2, columnspacing=1.4)
        fig.savefig(OUT / fname, metadata={'Creator': 'make_fig_r17.py', 'CreationDate': None})
        plt.close(fig)

    write_csv(OUT / 'fig5_timeline_data.csv', rows)
    # Level of each median curve before the move (median over 0.75-1.0 s) and its minimum within 0.5 s after the move.
    levels = {}
    for k, (name, scen, noise, nlabel, methods) in enumerate(shown):
        for m in methods:
            t, y = curves[(k, m)]
            pre = float(np.median(y[(t >= .75 - 1e-9) & (t <= 1.0 + 1e-9)])); low = float(np.min(y[(t > 1.0 + 1e-9) & (t <= 1.5 + 1e-9)]))
            levels[f'{name}|{scen}|{noise}|{m}'] = dict(pre_dB=pre, min_after_dB=low, drop_dB=pre - low)
    VALUES['fig5'] = dict(cells=[f'{n}|{s}' for n, s in TIMELINE_CELLS], l2_row_shown=l2rows, failed_runs=nfail,
                          median_curve_levels=levels,
                          failed_runs_per_panel={f'{sh[0]}|{sh[1]}|{sh[2]}': sum(nfail[f'{sh[0]}|{sh[1]}|{sh[2]}|{m}']
                                                                                  for m in sh[4]) for sh in shown},
                          ylim_dB={n: list(v) for n, v in ylims.items()})
    # Supplement: all eight panels. Main text: Room A (detected in most runs) and Room C (AR(1) noise: change missed
    # in most runs; harmonic noise: detected in most runs, with failed runs), the same curves and y ranges.
    draw(list(range(len(shown))), 'fig5_timeline.pdf', 206, .125)
    main = [k for k, sh in enumerate(shown) if sh[0] in ('E-A', 'E-C')]
    draw(main, 'fig5_timeline_main.pdf', 114, .215)


# ----------------------------------------------------------------------------------------------- fig 3
MARKERS = {'proposed': '*', 'FD-FxNLMS': 'o', 'MFBLMS': 's', 'convex FD-FxNLMS': '^', 'FDKF': 'D',
           'D1 FD-FxNLMS + det': '<', 'D2 switching FD-FxNLMS + det': '>', 'D3 FDKF + det': 'd',
           'RLS': 'v', 'VFF-RLS': 'h', 'RLS + CUSUM': 'p', 'RLS + det': 'P', 'SFTF-H + det': 'X'}
PANELS = [('A', 'Room A'), ('B', 'Room B'), ('C', 'Room C'), ('M_MM', 'measured paths')]
XLIM, YLIM = (1e5, 1e9), (.05, 6.)
HORIZON = (312 - 1 - CHANGE) * HOP   # largest recorded T_r (run not reconverged)


def fig3(summary):
    rec = defaultdict(list)
    for x in summary['recovery']:
        if x['metric'] == 'Tr_common' and x['method'] in ROWS:
            rec[(SET_ROOM[x['set']], x['method'])].append(x)
    cost = {(x['room'], x['method']): x for x in summary['costs']}
    rows = []
    for room, _ in PANELS:
        for m in ROWS:
            xs = rec[(room, m)]
            meds = [x['quantiles'][1] for x in xs]
            n = sum(x['n'] for x in xs)
            rows.append(dict(room=room, method=m, cells=len(xs), runs_evaluated=n,
                             runs_excluded=sum(x['excluded'] for x in xs),
                             unrecovered=sum(x['unrecovered'] for x in xs),
                             unrecovered_percent=100 * sum(x['unrecovered'] for x in xs) / n,
                             median_of_cell_medians_s=statistics.median(meds), min_cell_median_s=min(meds),
                             max_cell_median_s=max(meds), total_mean_ops=cost[(room, m)]['total_mean'],
                             total_max_ops=cost[(room, m)]['total_max']))
    dodge(rows)
    write_csv(OUT / 'fig3_data.csv', rows)
    VALUES['fig3'] = dict(max_unrecovered_percent=max(r['unrecovered_percent'] for r in rows),
                          horizon_s=HORIZON, max_abs_x_offset_decades=max(abs(r['x_offset_log10']) for r in rows))

    cmap = matplotlib.colormaps['Greys']
    norm = Normalize(0, 40, clip=True)
    fill = lambda p: cmap(.08 + .8 * norm(p))
    fig = plt.figure(figsize=(175 * MM, 150 * MM))
    gs = fig.add_gridspec(2, 2, left=.085, right=.87, top=.98, bottom=.2, hspace=.42, wspace=.25)
    for k, (room, label) in enumerate(PANELS):
        ax = fig.add_subplot(gs[k // 2, k % 2])
        ax.set_xscale('log'); ax.set_yscale('log')
        ax.set_xlim(XLIM); ax.set_ylim(YLIM)
        ax.axhline(HORIZON, color='#777777', lw=.7, ls=(0, (4, 3)), zorder=1)
        ax.text(XLIM[1] / 1.15, HORIZON * 1.06, 'end of the run', ha='right', va='bottom', fontsize=7.7, color='#555555')
        for r in (r for r in rows if r['room'] == room):
            x = r['total_mean_ops'] * 10 ** r['x_offset_log10']
            y = max(r['median_of_cell_medians_s'], YLIM[0])
            lo, hi = max(r['min_cell_median_s'], YLIM[0]), r['max_cell_median_s']
            ax.plot([x, x], [lo, hi], color='#808080', lw=.5, zorder=2)
            big = r['method'] == 'proposed'
            ax.plot([x], [y], marker=MARKERS[r['method']], ms=10 if big else 5.5, mfc=fill(r['unrecovered_percent']),
                    mec='black', mew=1.0 if big else .55, ls='none', zorder=5 if big else 4)
        ax.set_yticks([.1, .2, .5, 1, 2, 4], ['0.1', '0.2', '0.5', '1', '2', '4'])
        ax.yaxis.set_minor_locator(NullLocator())
        ax.xaxis.set_major_locator(LogLocator(base=10, numticks=8))
        ax.xaxis.set_major_formatter(LogFormatterMathtext(base=10))
        ax.xaxis.set_minor_locator(LogLocator(base=10, subs=(2, 5)))
        ax.xaxis.set_minor_formatter(NullFormatter())
        ax.set_xlabel('Mean operations per hop [operations]', labelpad=1)
        ax.set_ylabel('$T_{\\rm r}$ [s]', labelpad=2)
        ax.grid(axis='y', color='#ececec', lw=.5, zorder=0)
        clean_axes(ax)
        subcaption(ax, f'({chr(97 + k)}) {label}', y=-.2)
    cax = fig.add_axes([.905, .36, .015, .5])
    bar = fig.colorbar(matplotlib.cm.ScalarMappable(norm=norm, cmap=matplotlib.colors.ListedColormap(
        [fill(p) for p in np.linspace(0, 40, 256)])), cax=cax, ticks=range(0, 41, 10))
    bar.set_label('Runs not reconverged [%]', labelpad=3)
    bar.ax.tick_params(length=2.5, pad=2)
    handles = [Line2D([], [], marker=MARKERS[m], ms=8 if m == 'proposed' else 5.5, mfc='#bbbbbb', mec='black',
                      mew=.9 if m == 'proposed' else .55, ls='none') for m in ROWS]
    fig.legend(handles, [nm(m) for m in ROWS], loc='lower center', ncol=5, frameon=False, bbox_to_anchor=(.48, 0),
               handletextpad=.3, columnspacing=1.2)
    fig.savefig(OUT / 'fig3_tracking_cost.pdf', metadata={'Creator': 'make_fig_r17.py', 'CreationDate': None})
    plt.close(fig)


def dodge(rows, x_pt_per_decade=43., y_pt_per_decade=71.):
    """Horizontal offsets (log10 units) so that markers of one panel do not overlap; drawing only.

    The scales are the approximate panel sizes in points per decade; markers are 5.5 pt (proposed 10 pt)."""
    size = lambda r: 10. if r['method'] == 'proposed' else 5.5
    for room, _ in PANELS:
        pts = sorted((r for r in rows if r['room'] == room), key=lambda r: r['total_mean_ops'])
        placed = []
        for r in pts:
            lx = math.log10(r['total_mean_ops'])
            ly = math.log10(max(r['median_of_cell_medians_s'], YLIM[0]))
            off = 0.
            for _ in range(30):
                clash = [(px, s2) for px, py, s2 in placed
                         if abs(px - (lx + off)) < .5 * (size(r) + s2) / x_pt_per_decade
                         and abs(py - ly) < .5 * (size(r) + s2) / y_pt_per_decade]
                if not clash:
                    break
                off = max(px + .5 * (size(r) + s2) / x_pt_per_decade for px, s2 in clash) - lx
            r['x_offset_log10'] = round(off, 3)
            placed.append((lx + off, ly, size(r)))


# ----------------------------------------------------------------------------------------------- util
def write_csv(path, rows):
    with open(path, 'w', newline='') as handle:
        w = csv.DictWriter(handle, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    summary = json.loads(SUMMARY.read_text())
    a1, traces = load_records()
    fig4(a1, summary)
    fig5(a1, traces, summary)
    (OUT / 'fig_r17_values.json').write_text(json.dumps(VALUES, indent=1, sort_keys=True) + '\n')
    print(json.dumps(VALUES, indent=1)[:3000])


if __name__ == '__main__':
    main()
