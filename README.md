# Anchored block shrinkage for feedforward active noise control

This repository contains the code, the evaluation rules, the result summaries and the generators of the tables and
figures of the paper "Anchored block shrinkage for fast reconvergence of feedforward active noise control after abrupt
primary-path changes" (Y. Sugiura). Version 2.0.0 replaces the content of the earlier versions (PCG-WLS, v1.x), which
remain available under their tags and Zenodo versions.

The proposed method detects a change of the primary path, keeps the controller that was valid before the change as an
anchor, fits nested least-squares corrections of increasing order to the data after the change, and scales the
increments of these corrections toward the anchor by data-driven gains. The least-squares problems are solved by
preconditioned conjugate gradients with FFTs. In the code and the records, the method is the row `proposed` of the
runner `E-PCG-F` (class in `src/ffanc_norm/epcg.py`, settings in `results/final/rule17_configs.json`).

## Contents

| Path | Content |
|---|---|
| `src/ffanc_norm/` | Python package: proposed method, compared methods, room simulation, operation count |
| `experiments/` | Runners of the evaluation (`revision17*.py`), the laboratory paths (`lab_paths.py`) and their dependencies |
| `configs/`, `results/final/` | Room configurations and frozen settings of the proposed method and the ablation variants |
| `docs/current/` | Rule documents (in Japanese) that fixed the conditions, methods, metrics and decision rules before the runs they govern, with their SHA-256 seals |
| `results/r17*/` | Summaries and provenance of the evaluation runs (the per-run records are on Zenodo, see below) |
| `paper/v4/` | Generators of the tables (`make_tables.py`, `make_sup_*.py`), figures (`figs/`) and checks (`checks/`) of the paper |
| `mcu/` | C implementations and replay firmware for the Cortex-M7 measurement (`proposed/`, `fd_fxnlms/`) |
| `tools/measure/` | Measurement and conversion scripts of the laboratory impulse responses |
| `data/lab_ir/` | Description of the laboratory measurement (the impulse responses are on Zenodo) |
| `tests/` | Test suite |

## Correspondence to the paper

| Results | Rule | Records |
|---|---|---|
| Main evaluation (65 conditions, 13 methods, seeds 1000–1039) | 17, 17a, 17d | `results/r17/`, `results/r17d/eval/` |
| Ablation variants | 17b, 17c, 17d | `results/r17b/`, `results/r17c/`, `results/r17d/full_ridge/` |
| True change time | 17d | `results/r17d/oracle*` |
| Running anchor in all conditions | 17e | `results/r17e/`, `results/r17e_ext/` |
| Laboratory paths | 17f | `results/r17f/` |
| Diagnosis after the evaluation of the laboratory paths | 17g | `results/r17g/` |
| Microcontroller timing | – | `paper/v4/checks/mcu/`, `paper/v4/checks/mcu_timing.py` |

`paper/v4/make_tables.py` writes `paper/v4/tables/*.tex` and `values.json`. `make_sup_extra.py`, `make_sup_lab.py`
and `make_sup_17g.py` write the remaining tables. The scripts in `paper/v4/figs/` and `paper/v4/checks/` write the
figures and the checked numbers. The source comments in these scripts name the record of every quantity.

## Installation

Python 3.11 or later (the evaluation runs used Python 3.13):

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements-lock.txt
pip install -e .
```

## Tests

```sh
RLS_FAST=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PRA_NUM_THREADS=2 python -m pytest -q
```

## Reproducing the tables and figures

Download the record archive from Zenodo (below) and extract it in the repository root. Then run the generators from
`paper/v4`. No simulation is run:

```sh
cd paper/v4
python make_tables.py && python make_sup_extra.py && python make_sup_lab.py && python make_sup_17g.py
python figs/make_fig_r17.py && python figs/make_fig_shrink_dist.py && python figs/make_fig_lab_layout.py
python checks/mcu_timing.py && python checks/missed_stage.py && python checks/variance_regime.py
```

The regenerated tables equal the stored ones.

## Running simulations

The runners execute one condition and seed at a time. Example (Room A, AR(1) noise, 30 cm source move, seed 1000,
proposed method):

```sh
RLS_FAST=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PRA_NUM_THREADS=2 python - <<'PY'
import sys; sys.path[:0] = ['src', 'experiments']
import numpy as np, revision17_pipeline as P
cell = ('A', 'ar1', 'S2 src 30cm'); kind, prm = P.flags()[P.PROPOSED]; cfg = P.cfg_for(cell)
up = np.asarray(P.execute(cfg, 1000, 'fixed_binwise', {'mu': 0.}, cell[2])['uncontrolled_power'])
rec = P.measure(P.execute(cfg, 1000, kind, dict(prm), cell[2]), P.PROPOSED, prm, cell, 1000, up)
print(-rec['A1'], -rec['A2'])   # early and late attenuation [dB]
PY
```

It prints about 13.10 and 14.98. Floating-point trajectories depend on the versions of NumPy, SciPy and the BLAS and
on the thread count of pyroomacoustics (`PRA_NUM_THREADS`). Each `provenance.json` records the environment of its runs.
The runners check the SHA-256 seals of the rule documents and the settings files before they run.

The measured paths (MeshRIR) and the laboratory paths need their data. For MeshRIR, see below. For the laboratory
paths, extract the impulse-response archive from Zenodo into the repository root (`data/lab_ir/raw/`).

## Data on Zenodo

The Zenodo record of this version holds:

- `pcg-ffanc-v2.0.0-records.tar.gz`: the per-run records (`*.jsonl`) of all runs in `results/`.
- `pcg-ffanc-v2.0.0-lab-ir.tar.gz`: the impulse responses measured with the moving reference microphone
  (`data/lab_ir/raw/`, see `data/lab_ir/README.md`).
- the source archive of this release.

`ZENODO_MANIFEST.txt` lists the files of both archives with their SHA-256.

### MeshRIR

The measured paths use MeshRIR v1.1 (subset S32-M441) by S. Koyama, T. Nishida, K. Kimura, T. Abe, N. Ueno and
J. Brunnström, "MeshRIR: A dataset of room impulse responses on meshed grid points for evaluating sound field analysis
and synthesis methods," WASPAA 2021, https://doi.org/10.1109/WASPAA52581.2021.9632672. Dataset:
https://doi.org/10.5281/zenodo.5500451 (CC BY 4.0). The impulse responses are not redistributed here. Download
`S32-M441_npy.zip` into `data/meshrir/` and extract it there.

## License and citation

Code: MIT. Data, records and documentation: CC BY 4.0. Third-party code in `mcu/*/third_party/` keeps its own
license. See `LICENSE`. Citation metadata are in `CITATION.cff`.
