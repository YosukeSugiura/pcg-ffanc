| method (M = 512) | admissible cfgs (of grid) | selected | score (dB) | first failure of each dropped cfg (cfg: noise, cell, seed, time after the reference) |
|---|---|---|---|---|
| FD-FxNLMS | 1 of 6 | 0 {'mu': 0.2} | -14.66 | 1: harmonic, R2, 303, 4.00 s; 2: harmonic, R1, 301, 4.00 s; 3: harmonic, R1, 301, 2.72 s; 4: harmonic, S8, 305, 2.29 s; 5: harmonic, S8, 300, 0.91 s |
| leaky FD-FxNLMS | 1 of 6 | 5 {'mu': 0.35, 'leak': 0.01} | -14.77 | 0: harmonic, R1, 301, 2.74 s; 1: harmonic, R1, 301, 2.74 s; 2: harmonic, R1, 301, 3.09 s; 3: harmonic, R1, 301, 4.00 s; 4: harmonic, R2, 303, 4.00 s |
| convex FD-FxNLMS | 3 of 6 | 4 {'mu_fast': 0.9, 'mu_slow': 0.35, 'mu_a': 1.0} | -15.27 | 1: harmonic, S8, 308, 2.18 s; 3: harmonic, S8, 300, 0.78 s; 5: harmonic, S8, 308, 2.16 s |
| RLS | 5 of 6 | 1 {'lam': 0.9995, 'delta': 0.01} | -15.24 | 0: ar1, S8, 300, 2.98 s |
| VFF-RLS | 4 of 6 | 3 {'N0': 500.0, 'lam_min': 0.9995, 'delta': 0.001} | -15.13 | 0: ar1, S7, 300, 3.97 s; 1: ar1, S7, 301, 3.98 s |
| FDKF | 6 of 6 | 4 {'P0': 10.0, 'gain_scale': 4.0, 'A': 0.9999} | -13.95 |  |
