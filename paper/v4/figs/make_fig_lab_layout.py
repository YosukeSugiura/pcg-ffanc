"""Layout of the laboratory measurement (Supplement, Section sup:lab). Top view, distances as measured with a tape
(docs/measurement/QA_2026-12-02.txt, Rule 17f). CHECK: the side of the sideways moves relative to the control
loudspeaker was not recorded; drawn on the opposite side."""
import pathlib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.family': 'serif', 'font.size': 8, 'axes.linewidth': .6})
fig, ax = plt.subplots(figsize=(4.2, 3.7))
import matplotlib.patches as mp
# Room 1.2 m x 1.4 m (author, 2026-12-03, corrected); error microphone 0.2 m from the back wall, 0.5 and 0.7 m from the side walls.
# Control loudspeaker and sideways moves toward the farther (0.7 m) side wall (author, 2026-12-03).
ax.add_patch(mp.Rectangle((-0.2, -0.5), 1.4, 1.2, fill=False, lw=.8, ec='0.5'))
ax.text(1.17, 0.66, 'Walls of the room', ha='right', va='top', fontsize=8, color='0.4')
k = dict(color='k', ls='none')
ax.plot([0.90], [0], marker='s', ms=7, **k)
ax.plot([0], [0.11], marker='s', ms=6, mfc='white', **k)
ax.plot([0], [0], marker='o', ms=5, **k)
ax.plot([0.60], [0], marker='o', ms=5, mfc='white', **k)
ax.plot([0.62, 0.65, 0.70, 0.80], [0, 0, 0, 0], marker='x', ms=4, mew=.8, **k)
ax.plot([0.60, 0.60], [0.10, 0.20], marker='+', ms=5, mew=.8, **k)
ax.plot([0.60, 0.60], [0.02, 0.05], marker='+', ms=5, mew=.8, color='0.6', ls='none')
a = dict(arrowstyle='->', lw=.6, color='k', shrinkA=0, shrinkB=0)
ax.annotate('', xy=(0.80, -0.035), xytext=(0.62, -0.035), arrowprops=a)
ax.annotate('', xy=(0.635, 0.20), xytext=(0.635, 0.02), arrowprops=a)
t = dict(fontsize=8, ha='center')
ax.text(1.02, 0.05, 'Noise source', **t)
ax.text(0.0, 0.155, 'Control loudspeaker', ha='left', fontsize=8)
ax.text(0.0, -0.10, 'Error\nmicrophone', va='center', **t)
ax.text(0.52, -0.10, 'Reference\nmicrophone', va='center', **t)
ax.text(0.97, -0.19, 'toward the source\n2, 5, 10, 20 cm', va='center', **t)
ax.text(0.58, 0.30, 'sideways\n2, 5, 10, 20 cm', ha='right', va='center', fontsize=8)
ax.set_aspect('equal'); ax.set_xlim(-0.25, 1.25); ax.set_ylim(-0.55, 0.75)
ax.set_xlabel('$x$ [m]'); ax.set_ylabel('$y$ [m]')
ax.set_xticks([-0.2, 0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2]); ax.set_yticks([-0.4, -0.2, 0, 0.2, 0.4, 0.6])
ax.tick_params(width=.6, length=2.5)
fig.savefig(pathlib.Path(__file__).resolve().parent / 'fig_lab_layout.pdf', bbox_inches='tight', pad_inches=.02)
