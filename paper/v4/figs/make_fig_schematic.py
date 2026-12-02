"""Figures 1 and 2 of manuscript v4 (schematics, no data). Usage: python paper/v4/figs/make_fig_schematic.py"""
import pathlib, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
plt.rcParams.update({'font.family': 'serif', 'font.size': 8, 'mathtext.fontset': 'cm'})
D = pathlib.Path(__file__).parent
MM = 1 / 25.4
INK, GRAY, C1, C2, C3 = '#1a1a1a', '#4d4d4d', '#c9dcec', '#f3dfb5', '#cfe5cf'

def block_orders(n_b, M=512, grid=(64, 128, 256, 512), min_size=5):
    """Nested orders m_1 < ... < m_J = m_top of the method (Section 3.4 of the manuscript)."""
    m_top = min(M, n_b // 2)
    orders = []
    for g in grid:
        if g < m_top and (not orders or g - orders[-1] >= min_size) and m_top - g >= min_size:
            orders.append(g)
    return orders + [m_top]


def fig_event():
    """Figure 1: segments A and B around the estimated change point, and the nested blocks for three n_B."""
    with plt.rc_context({'font.size': 8.3}):
        _fig_event()


def _fig_event():
    M, cases = 512, [256, 640, 1024]
    fig = plt.figure(figsize=(160 * MM, 106 * MM))   # print width, no scaling
    ax = fig.add_axes([.02, .725, .96, .27]); ax.axis('off')
    unit = 128                                           # samples per hop
    ax.set_xlim(-4.8, 12.2); ax.set_ylim(-1.3, 1.25)
    ax.add_patch(Rectangle((-4.6, 0), 4.6, .7, fc='#d9d9d9', ec=INK, lw=.6))
    ax.text(-2.3, .35, 'pre-change segment\nanchor $\\mathbf{w}_{\\rm a}$', ha='center', va='center',
            linespacing=1.3)
    ax.add_patch(Rectangle((0, 0), cases[-1] / unit, .7, fc='white', ec=INK, lw=.6))
    ax.text(cases[-1] / unit / 2, .85, r'post-change segment ($n$ samples, grows with time)', ha='center', va='bottom')
    ax.plot([0, 0], [-.45, .95], color=INK, lw=.9, ls='--')
    ax.text(0, -.5, r'estimated change point $\hat\tau$', ha='center', va='top')
    ax.annotate('', xy=(cases[-1] / unit + 2.6, -1.15), xytext=(-4.6, -1.15), arrowprops=dict(arrowstyle='->', lw=.7, color=INK))
    ax.text(cases[-1] / unit + 2.6, -1.05, 'time', ha='right', va='bottom')
    for k, n in enumerate(cases):
        x = n / unit
        ax.plot([x, x], [-.15, .7], color=INK, lw=.6)
        ax.text(x, -.2, f'({"i" * (k + 1)}) $n={n}$', ha='center', va='top', fontsize=8.3)
    ax.text(cases[-1] / unit + .25, .35, r'$\cdots$', va='center')
    ax.text(4, -1.3, '(a) Segments around the estimated change point', ha='center', va='top')

    bx = fig.add_axes([.02, .0, .96, .665]); bx.axis('off')
    x0, w = 2.3, 10.2                                     # tap axis: 0 .. M mapped to x0 .. x0 + w
    tx = lambda m: x0 + w * m / M
    h, gap, sep = .22, .035, .40                            # bar height, gap between bars, gap between frames
    stacks = [block_orders(n, M) for n in cases]
    top = sum(len(o) * (h + gap) for o in stacks) + sep * (len(cases) - 1)
    bx.set_xlim(-.5, 13.0); bx.set_ylim(-.98, top + .02)
    grays = ['#d9d9d9', '#bfbfbf', '#a6a6a6', '#8c8c8c']
    y_top = top
    for k, (n, orders) in enumerate(zip(cases, stacks)):
        m_top = orders[-1]
        y_bot = y_top - len(orders) * (h + gap) + gap
        bx.text(-.4, (y_top + y_bot) / 2, f'({"i" * (k + 1)})', ha='left', va='center')
        bx.text(.45, (y_top + y_bot) / 2, f'$m_{{\\rm top}}={m_top}$', ha='left', va='center', fontsize=8.3)
        prev = 0
        for j, m in enumerate(orders):
            y = y_top - (j + 1) * (h + gap) + gap
            if prev > 0:                                 # taps of the lower orders, which block j also changes
                bx.add_patch(Rectangle((tx(0), y), tx(prev) - tx(0), h, fc='#f7f7f7', ec=INK, lw=.5))
            bx.add_patch(Rectangle((tx(prev), y), tx(m) - tx(prev), h, fc=grays[j], ec=INK, lw=.6))
            bx.text((tx(prev) + tx(m)) / 2, y + h / 2, f'$\\lambda_{j + 1}\\mathbf{{\\Delta}}_{j + 1}$',
                    ha='center', va='center', fontsize=8)
            prev = m
        if m_top < M:
            bx.add_patch(Rectangle((tx(m_top), y_bot), tx(M) - tx(m_top), y_top - y_bot, fc='white', ec=INK, lw=.6,
                                   hatch='////'))
            bx.text((tx(m_top) + tx(M)) / 2, (y_top + y_bot) / 2, r'kept at $\mathbf{w}_{\rm a}$', ha='center',
                    va='center', fontsize=8.3, bbox=dict(fc='white', ec='none', pad=.6))
        for m in [0] + orders:
            bx.text(tx(m), y_bot - .04, f'{m}', ha='center', va='top', fontsize=8)
        y_top = y_bot - sep
    bx.text(.45, y_bot - .04, 'order $m$', ha='left', va='top', fontsize=8.3)
    from matplotlib.patches import Patch
    bx.legend([Patch(fc='#f7f7f7', ec=INK, lw=.5), Patch(fc=grays[2], ec=INK, lw=.6), Patch(fc='white', ec=INK, lw=.6, hatch='////')],
              ['taps of the lower orders', 'new taps of the block', 'taps kept at the anchor'], loc='upper center',
              bbox_to_anchor=(.5, .135), ncol=3, frameon=False, fontsize=8.3, handlelength=1.8, columnspacing=1.6)
    bx.text(tx(M / 2), -.80, '(b) Orders and blocks of the controller in the frames (i)–(iii)', ha='center', va='top')
    fig.savefig(D / 'fig1_event.pdf'); plt.close(fig)

def fig_flow():
    """Figure 1: the three branches of a frame (new detection, recovery phase, no recovery phase)."""
    fig, ax = plt.subplots(figsize=(170 * MM, 46 * MM)); ax.set_xlim(0, 17.2); ax.set_ylim(0, 3.3); ax.axis('off')
    W, H, Y1, Y0 = 1.9, 1.15, 1.95, 0.15
    GAPS = [0.75, 1.15, 1.6, 0.8, 0.8]                    # wider gaps where an arrow carries a label
    XS = [0.05 + i * W + sum(GAPS[:i]) for i in range(6)]
    def box(i, y, t, fc='white'):
        x = XS[i]
        ax.add_patch(FancyBboxPatch((x, y), W, H, boxstyle='round,pad=0.03,rounding_size=0.08', fc=fc, ec=INK, lw=0.7))
        ax.text(x + W / 2, y + H / 2, t, ha='center', va='center', fontsize=6.9)
        return x
    def arr(x0, y0, x1, y1, t=None, c=INK, dy=0.08, ha='center'):
        ax.annotate('', xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle='->', lw=0.7, color=c))
        if t: ax.text((x0 + x1) / 2, max(y0, y1) + dy, t, ha=ha, va='bottom', fontsize=6.6, color=c)
    xs = [box(0, Y1, 'Update\nstatistics'), box(1, Y1, 'Stage 1:\nresidual\ntest'), box(2, Y1, 'Stage 2:\nscore test'),
          box(3, Y1, 'Locate $\\hat\\tau$,\nre-estimate\nanchor $\\mathbf{w}_{\\rm a}$'), box(4, Y1, 'Anchored\nblock\nshrinkage', C3)]
    xd = box(3, Y0, 'Recovery\nphase?', '#f4f4f4')
    xp = box(4, Y0, 'Windowed\nPCG', C1)
    xu = box(5, (Y1 + Y0) / 2, 'Update\ncontroller\n$\\mathbf{w}$')
    ym, yb = Y1 + H / 2, Y0 + H / 2
    arr(xs[0] + W, ym, xs[1], ym); arr(xs[1] + W, ym, xs[2], ym, 'Flag'); arr(xs[2] + W, ym, xs[3], ym, 'Change')
    arr(xs[3] + W, ym, xs[4], ym)
    yu = (Y1 + Y0) / 2 + H / 2
    arr(xs[4] + W, ym, xu, yu + 0.2); arr(xp + W, yb, xu, yu - 0.2)
    # no detection: from stage 1 (no flag) and stage 2 (no detection) to the state test
    for k, lab in ((1, 'No flag'), (2, 'No change')):
        cx = xs[k] + W / 2
        ax.plot([cx, cx], [Y1, yb], color=GRAY, lw=0.7)
        ax.text(cx + 0.08, (Y1 + yb) / 2 + 0.1, lab, ha='left', va='center', fontsize=6.8, color=GRAY)
    ax.plot([xs[1] + W / 2, xd - 0.1], [yb, yb], color=GRAY, lw=0.7)
    arr(xd - 0.12, yb, xd, yb, c=GRAY)
    arr(xd + W, yb, xp, yb, 'No', dy=0.05)
    arr(xd + W * 0.75, Y0 + H, xs[4] + W * 0.25, Y1)
    ax.text((xd + W * 0.75 + xs[4] + W * 0.25) / 2 + 0.22, (Y0 + H + Y1) / 2 - 0.05, 'Yes', ha='left', va='top', fontsize=6.6, color=INK)
    fig.savefig(D / 'fig2_flow.pdf', bbox_inches='tight'); plt.close(fig)

if __name__ == '__main__':
    fig_event(); fig_flow()
