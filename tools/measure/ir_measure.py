"""Impulse-response measurement with an exponential sine sweep (ESS).

Subcommands
  devices                      list audio devices
  loopback  --out DIR          electrical loopback (output cable to input) to get the round-trip latency
  measure   --out DIR --name N play the sweep from one output channel and record all input channels
  check     FILE.npz           print level, noise floor and signal-to-noise ratio of a take
  selftest                     offline test of the sweep and the deconvolution (no audio device)

Each take is one .npz (raw recording, impulse responses, sweep parameters) and one .json (metadata).
Nothing is overwritten: an existing name stops the script.
"""
import argparse, datetime, hashlib, json, pathlib, sys
import numpy as np

FS = 48000                      # 48 kHz, 1/6 gives the 8 kHz of the simulations
F1, F2 = 40.0, 22000.0          # sweep range [Hz]
T_SWEEP, T_TAIL = 6.0, 1.5      # sweep length and silence after it [s]
REPEATS = 3
FADE = 0.02                     # fade in/out [s]
IR_LEN = 2 * FS                 # kept IR length [samples]


def sweep(fs=FS, f1=F1, f2=F2, t=T_SWEEP, fade=FADE):
    n = int(round(t * fs)); k = np.arange(n) / fs
    r = np.log(f2 / f1)
    x = np.sin(2 * np.pi * f1 * t / r * (np.exp(k / t * r) - 1.0))
    m = int(round(fade * fs)); w = 0.5 - 0.5 * np.cos(np.pi * np.arange(m) / m)
    x[:m] *= w; x[-m:] *= w[::-1]
    return x


def excitation(amplitude, fs=FS, repeats=REPEATS):
    one = np.concatenate([amplitude * sweep(fs), np.zeros(int(round(T_TAIL * fs)))])
    return np.tile(one, repeats), len(one)


def deconvolve(rec, x, period, repeats=REPEATS, ir_len=IR_LEN, eps=1e-6):
    """Average the repeats and divide by the sweep spectrum (regularized outside the sweep band)."""
    rec = np.asarray(rec, float)
    rec = np.pad(rec, (0, max(0, period * repeats - len(rec))))[:period * repeats]
    avg = rec.reshape(repeats, period).mean(axis=0)
    X = np.fft.rfft(np.pad(x, (0, period - len(x)))); Y = np.fft.rfft(avg)
    H = Y * np.conj(X) / (np.abs(X) ** 2 + eps * np.max(np.abs(X)) ** 2)
    return np.fft.irfft(H, period)[:ir_len]


def snr_db(rec, period, repeats=REPEATS, noise=None):
    """Sweep power against the noise recording (or against the difference between repeats)."""
    r = np.asarray(rec, float)[:period * repeats].reshape(repeats, period)
    sig = np.mean(r.mean(axis=0) ** 2)
    if noise is not None: nz = np.mean(np.asarray(noise, float) ** 2)
    elif repeats > 1: nz = np.mean((r - r.mean(axis=0)) ** 2) * repeats / (repeats - 1)
    else: return float('nan')
    return float(10 * np.log10(sig / max(nz, 1e-30)))


def room_metrics(h, fs=FS):
    """T20 from the Schroeder decay (-5 to -25 dB) and direct-to-reverberant ratio (+-2.5 ms around the peak)."""
    h = np.asarray(h, float); k = int(np.argmax(np.abs(h))); w = int(0.0025 * fs)
    e = h[k:] ** 2; edc = 10 * np.log10(np.maximum(np.cumsum(e[::-1])[::-1] / e.sum(), 1e-12))
    i5, i25 = np.argmax(edc <= -5), np.argmax(edc <= -25)
    t20 = float('nan')
    if i25 > i5 > 0:
        t = np.arange(i5, i25) / fs; slope = np.polyfit(t, edc[i5:i25], 1)[0]; t20 = float(-60 / slope)
    direct = np.sum(h[max(k - w, 0):k + w] ** 2); rest = np.sum(h ** 2) - direct
    return dict(t20_s=t20, drr_db=float(10 * np.log10(direct / max(rest, 1e-30))),
                energy_after_150ms=float(np.sum(h[k + int(.15 * fs):] ** 2) / np.sum(h ** 2)))


def _sd():
    try:
        import sounddevice as sd
    except Exception as e:                                   # pragma: no cover
        sys.exit(f'sounddevice is required for audio I/O: {e}')
    return sd


def _play_record(sig, out_ch, n_out, n_in, device, fs):
    sd = _sd()
    out = np.zeros((len(sig) + fs // 2, n_out)); out[:len(sig), out_ch] = sig
    rec = sd.playrec(out, samplerate=fs, channels=n_in, device=device, dtype='float32', blocking=True)
    return np.asarray(rec, float)


def _save(out, name, arrays, meta):
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    f = out / f'{name}.npz'
    if f.exists(): sys.exit(f'{f} exists; choose another name (takes are never overwritten)')
    np.savez_compressed(f, **arrays)
    meta = dict(meta, file=f.name, sha256=hashlib.sha256(f.read_bytes()).hexdigest(),
                time=datetime.datetime.now().astimezone().isoformat(timespec='seconds'),
                sweep=dict(fs=FS, f1=F1, f2=F2, t_sweep=T_SWEEP, t_tail=T_TAIL, repeats=REPEATS, fade=FADE))
    (out / f'{name}.json').write_text(json.dumps(meta, indent=1, ensure_ascii=False) + '\n')
    return f


def cmd_measure(a, kind='measure'):
    sig, period = excitation(a.amplitude)
    sd = _sd()
    noise = sd.rec(int(2 * FS), samplerate=FS, channels=a.inputs, device=a.device, dtype='float32', blocking=True)
    rec = _play_record(sig, a.out_channel, a.outputs, a.inputs, a.device, FS)
    x = a.amplitude * sweep()
    irs = np.stack([deconvolve(rec[:, c], x, period) for c in range(a.inputs)])
    info = []
    for c in range(a.inputs):
        peak = float(np.max(np.abs(rec[:, c]))); snr = snr_db(rec[:, c], period, noise=noise[:, c])
        info.append(dict(input=c, peak=peak, clipped=bool(peak >= 0.99), snr_db=snr, ir_peak_sample=int(np.argmax(np.abs(irs[c])))))
        print(f'input {c}: peak {peak:.3f}{"  CLIPPED" if peak >= 0.99 else ""}, SNR {snr:.1f} dB, IR peak at sample {info[-1]["ir_peak_sample"]}')
    meta = dict(kind=kind, out_channel=a.out_channel, amplitude=a.amplitude, device=str(a.device), inputs=info,
                note=a.note, position=a.position, temperature_c=a.temperature)
    f = _save(a.out, a.name, dict(rec=rec.astype('float32'), noise=np.asarray(noise, 'float32'), ir=irs), meta)
    print('saved', f)


def cmd_check(a):
    d = np.load(a.file); rec = d['rec']; period = int(round((T_SWEEP + T_TAIL) * FS))
    for c in range(rec.shape[1]):
        print(f'input {c}: peak {np.max(np.abs(rec[:, c])):.3f}, SNR {snr_db(rec[:, c], period, noise=d["noise"][:, c]):.1f} dB, '
              f'repeat SNR {snr_db(rec[:, c], period):.1f} dB, IR peak at sample {int(np.argmax(np.abs(d["ir"][c])))}')
        m = room_metrics(d['ir'][c])
        print(f'         T20 {m["t20_s"]:.3f} s, DRR {m["drr_db"]:.1f} dB, energy after 150 ms {100 * m["energy_after_150ms"]:.2f} %')


def cmd_selftest(_):
    g = np.random.default_rng(0)
    h = np.zeros(4000); h[137] = 1.0; h[137:1500] += 0.3 * g.standard_normal(1363) * np.exp(-np.arange(1363) / 200)
    from scipy.signal import butter, lfilter
    b, c = butter(4, [80 / (FS / 2), 18000 / (FS / 2)], 'band'); h = lfilter(b, c, h)
    sig, period = excitation(0.5)
    rec = np.convolve(sig, h)[:len(sig)] + 1e-3 * g.standard_normal(len(sig))
    est = deconvolve(rec, 0.5 * sweep(), period)
    H0, H1 = np.fft.rfft(h, 8192), np.fft.rfft(est[:8192])
    f = np.fft.rfftfreq(8192, 1 / FS); band = (f > 100) & (f < 16000)
    err = 10 * np.log10(np.sum(np.abs(H0[band] - H1[band]) ** 2) / np.sum(np.abs(H0[band]) ** 2))
    print(f'peak at {int(np.argmax(np.abs(est)))} (true 137+filter delay), in-band error {err:.1f} dB, SNR {snr_db(rec, period):.1f} dB')
    assert err < -30, err
    g2 = np.random.default_rng(1); t = np.arange(FS) / FS
    r = np.zeros(FS); r[100] = 1; r[200:] += g2.standard_normal(FS - 200) * 0.05 * np.exp(-6.91 * t[200:] / 0.4)
    m = room_metrics(r); print(f'synthetic room (T60 0.4 s): T20 {m["t20_s"]:.3f} s, DRR {m["drr_db"]:.1f} dB')
    assert abs(m['t20_s'] - 0.4) < 0.05, m
    print('selftest ok')


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest='cmd', required=True)
    s.add_parser('devices'); s.add_parser('selftest')
    for name in ('loopback', 'measure'):
        q = s.add_parser(name)
        q.add_argument('--out', required=True); q.add_argument('--name', required=True)
        q.add_argument('--device', default=None, help='device name or index (see "devices")')
        q.add_argument('--out-channel', type=int, default=0, help='output channel that plays the sweep (0-based)')
        q.add_argument('--outputs', type=int, default=2); q.add_argument('--inputs', type=int, default=2)
        q.add_argument('--amplitude', type=float, default=0.25, help='digital peak amplitude of the sweep')
        q.add_argument('--position', default='', help='label of the position (see PLAN.md)')
        q.add_argument('--temperature', type=float, default=None); q.add_argument('--note', default='')
    c = s.add_parser('check'); c.add_argument('file')
    a = p.parse_args()
    if a.cmd == 'devices': print(_sd().query_devices())
    elif a.cmd == 'selftest': cmd_selftest(a)
    elif a.cmd == 'check': cmd_check(a)
    else: cmd_measure(a, a.cmd)


if __name__ == '__main__':
    main()
