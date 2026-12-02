# Impulse responses measured with a moving reference microphone

These are the measurements of the laboratory paths of the paper (Section 5.5 and Supplement S9). They were recorded on
2026-12-02. License: CC BY 4.0 (see `LICENSE` in the repository root).

## Setup

- Room with sound-absorbing treatment, 1.2 m by 1.4 m, height 2.2 m. At the error microphone, T20 was 0.19 s for the
  primary path and 0.08 s for the secondary path.
- Error microphone 0.8 m above the floor, 0.2 m from one wall and 0.5 m from a side wall. All units at the same height.
- Noise source 0.90 m in front of the error microphone, facing it along the 1.4 m side.
- Control loudspeaker about 0.11 m from the error microphone, at 90 degrees to the direction of the source, on the side
  of the farther (0.7 m) side wall.
- Reference microphone between the source and the error microphone, 0.60 m from the latter. It was moved by 2, 5, 10
  and 20 cm toward the source (`_f`) and by 2, 5, 10 and 20 cm sideways (`_t`), toward the farther side wall.
- Loudspeakers: ONKYO GX-D90 (one unit as the noise source, the other as the control loudspeaker). Microphones: two
  audio-technica AT-X11. Interface: Roland Rubix24, 48 kHz.

Fig. S2 of the Supplement shows the layout. `paper/v4/figs/make_fig_lab_layout.py` draws it.

## Channels

| Channel | Meaning |
|---|---|
| output 1 | noise source |
| output 0 | control loudspeaker |
| input 0 | error microphone |
| input 1 | reference microphone |

## Files in `raw/`

Each take is a pair `NAME.npz` and `NAME.json`. The npz holds `rec` (recording, float32, samples x inputs), `noise`
(background recording, float32) and `ir` (impulse responses, float64, inputs x samples, 48 kHz). The json holds the
sweep parameters, the output channel, the SNR per input, the peak sample and the SHA-256 of the npz.

| Take | Content |
|---|---|
| `S_start`, `S_end` | control loudspeaker (output 0), before and after the session |
| `R00_1` | noise source, reference microphone at the start position (reference for the moves toward the source) |
| `R02_f` ... `R20_f` | noise source, reference microphone moved toward the source |
| `R00_2`, `R00_2_retry` | noise source, second and third measurement at the start position (`R00_2_retry` is the reference for the sideways moves) |
| `R02_t` ... `R20_t` | noise source, reference microphone moved sideways |
| `LB_start`, `LB_end` | loopback through a cable, before and after the session (round-trip latency) |
| `LB_asio_*`, `LB_direct_*`, `LB_test_*` | loopback trials of the setup |

Each path was measured with an exponential sine sweep from 40 Hz to 22 kHz of 6 s with a silent tail of 1.5 s,
repeated three times.

## Processing used in the paper

`experiments/lab_paths.py` (Rule 17f, `docs/current/REVISION_RULE_17f.md`) checks the SHA-256 of every take, removes
the round-trip latency of 2559 samples (mean of `LB_start` and `LB_end`), aligns each noise-source take by an integer
shift so that the direct peak of the path to the error microphone matches that of `R00_1`, resamples to 8 kHz and
truncates to 1200 taps (primary path and path to the reference microphone) and 512 taps (secondary path).
`QA_2026-12-02.txt` is the output of `tools/measure/qa_lab_takes.py` on these takes. `tools/measure/ir_measure.py`
is the measurement script.
