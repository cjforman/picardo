"""spectrum.py: pitch and harmonic content of a recording, frame by frame.

Reads a WAV (mono or stereo, 16 or 32 bit), frames it with a Hann window,
and for each frame estimates the level, the fundamental (harmonic product
spectrum with a parabolic peak refinement) and the amplitude of harmonics
1..N relative to the fundamental.  Prints a timeline and, with --plot, saves
a spectrogram with the detected fundamental and the harmonic levels on it.
numpy only; matplotlib for the plot if present.

    python analysis/spectrum.py REC.wav [--from S --to S] [--step 0.25] [--plot out.png]
    python analysis/spectrum.py REC.wav --segments     list sustained notes (start, end, f0, note)
"""
import argparse
import math
import os
import sys
import wave

import numpy as np

NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def read_wav(path):
    with wave.open(path, "rb") as w:
        n, ch, sw, sr = w.getnframes(), w.getnchannels(), w.getsampwidth(), w.getframerate()
        raw = w.readframes(n)
    dtype = {1: np.int8, 2: np.int16, 4: np.int32}[sw]
    x = np.frombuffer(raw, dtype=dtype).astype(float) / float(2 ** (8 * sw - 1))
    if ch > 1:
        x = x.reshape(-1, ch).mean(axis=1)
    return x, sr


def note_name(f, a4=440.0):
    if not f or f <= 0:
        return "-", 0.0
    m = 69 + 12 * math.log2(f / a4)
    n = int(round(m))
    return f"{NAMES[n % 12]}{n // 12 - 1}", 100.0 * (m - n)


def frame_spectrum(x, sr, t, win_s=0.1):
    n = int(win_s * sr)
    i = int(t * sr)
    if i + n > len(x):
        return None, None
    seg = x[i:i + n] * np.hanning(n)
    nfft = 1 << (n - 1).bit_length() << 2
    spec = np.abs(np.fft.rfft(seg, nfft)) * 2.0 / n
    freqs = np.fft.rfftfreq(nfft, 1.0 / sr)
    return freqs, spec


def hps_f0(freqs, spec, f_lo=150.0, f_hi=3000.0, n_harm=4):
    """Harmonic product spectrum fundamental, refined by a parabola."""
    df = freqs[1] - freqs[0]
    logs = np.log(spec + 1e-12)
    prod = logs.copy()
    for h in range(2, n_harm + 1):
        dec = logs[::h]
        prod[:len(dec)] += dec
    lo, hi = int(f_lo / df), int(f_hi / df)
    i = lo + int(np.argmax(prod[lo:hi]))
    y0, y1, y2 = prod[i - 1], prod[i], prod[i + 1]
    denom = y0 - 2 * y1 + y2
    shift = 0.5 * (y0 - y2) / denom if denom != 0 else 0.0
    f0 = (i + shift) * df
    # snap to the strongest spectral peak within 3 % of the estimate
    f0 = max(f0, f_lo)
    j0, j1 = int(f0 * 0.97 / df), max(int(f0 * 1.03 / df) + 1, int(f0 * 0.97 / df) + 2)
    j = j0 + int(np.argmax(spec[j0:j1]))
    y0, y1, y2 = spec[j - 1], spec[j], spec[j + 1]
    denom = y0 - 2 * y1 + y2
    shift = 0.5 * (y0 - y2) / denom if denom != 0 else 0.0
    return (j + shift) * df


def harmonics_db(freqs, spec, f0, n=8, tol=0.04):
    """Peak level of each harmonic within +-tol of n f0, dB re the fundamental."""
    df = freqs[1] - freqs[0]
    out = []
    for k in range(1, n + 1):
        lo, hi = int(k * f0 * (1 - tol) / df), int(k * f0 * (1 + tol) / df) + 1
        hi = max(hi, lo + 1)
        if hi >= len(spec) or f0 <= 0:
            out.append(float("nan"))
            continue
        out.append(20 * math.log10(spec[lo:hi].max() + 1e-12))
    ref = out[0]
    return [v - ref for v in out], ref


def analyse(x, sr, t0, t1, step, win_s=0.1, n_harm=8):
    rows = []
    t = t0
    while t + win_s <= t1:
        freqs, spec = frame_spectrum(x, sr, t, win_s)
        if freqs is None:
            break
        seg = x[int(t * sr):int((t + win_s) * sr)]
        level = 20 * math.log10(np.sqrt(np.mean(seg ** 2)) + 1e-9)
        f0 = hps_f0(freqs, spec)
        h, ref = harmonics_db(freqs, spec, f0, n_harm)
        # tonal if the fundamental's peak stands well above the median of the spectrum
        noise = 20 * math.log10(np.median(spec[int(150 / (freqs[1] - freqs[0])):]) + 1e-12)
        rows.append({"t": t, "level_db": level, "f0": f0, "peak_db": ref, "noise_db": noise,
                     "tonal": (ref - noise) > 25 and level > -45, "harm_db": h})
        t += step
    return rows


def segments(rows, min_len=0.4):
    """Runs of tonal frames with a steady fundamental (within 3 %)."""
    out = []
    cur = []
    for r in rows:
        if r["tonal"] and (not cur or abs(r["f0"] / cur[-1]["f0"] - 1) < 0.03):
            cur.append(r)
        else:
            if cur and cur[-1]["t"] - cur[0]["t"] >= min_len:
                out.append(cur)
            cur = [r] if r["tonal"] else []
    if cur and cur[-1]["t"] - cur[0]["t"] >= min_len:
        out.append(cur)
    return out


def summarise(seg):
    f0 = float(np.median([r["f0"] for r in seg]))
    h = np.nanmedian(np.array([r["harm_db"] for r in seg]), axis=0)
    name, cents = note_name(f0)
    return {"start": seg[0]["t"], "end": seg[-1]["t"], "f0": f0, "note": name, "cents": cents,
            "harm_db": [float(v) for v in h], "level_db": float(np.median([r["level_db"] for r in seg]))}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("wav")
    ap.add_argument("--from", dest="t0", type=float, default=0.0)
    ap.add_argument("--to", dest="t1", type=float)
    ap.add_argument("--step", type=float, default=0.25)
    ap.add_argument("--segments", action="store_true")
    ap.add_argument("--plot")
    args = ap.parse_args(argv)
    x, sr = read_wav(args.wav)
    dur = len(x) / sr
    t1 = args.t1 if args.t1 else dur
    rows = analyse(x, sr, args.t0, t1, args.step)
    print(f"{args.wav}: {dur:.1f} s at {sr} Hz; {len(rows)} frames of 0.1 s every {args.step} s")
    if args.segments:
        segs = [summarise(s) for s in segments(rows)]
        print("sustained notes (start-end s, f0, nearest note, cents, level dBFS; harmonics 2..8 dB re fundamental):")
        for s in segs:
            print(f"  {s['start']:6.2f}-{s['end']:6.2f}  {s['f0']:7.1f} Hz  {s['note']:4s} {s['cents']:+5.0f}  "
                  f"{s['level_db']:5.1f} | " + " ".join(f"{v:+5.1f}" for v in s["harm_db"][1:]))
        if not segs:
            print("  none")
    else:
        print("   t     level   f0      note  cents tonal | harmonics 2..8 dB re fundamental")
        for r in rows:
            name, cents = note_name(r["f0"])
            print(f"{r['t']:6.2f} {r['level_db']:6.1f} {r['f0']:7.1f} {name:5s} {cents:+5.0f} {'  *' if r['tonal'] else '   '} | "
                  + " ".join(f"{v:+5.1f}" for v in r["harm_db"][1:]))
    if args.plot:
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
        except ImportError:
            print("no matplotlib in this environment; no plot")
            return 0
        n = int(0.05 * sr)
        hop = n // 2
        nfft = 4096
        frames = range(int(args.t0 * sr), int(t1 * sr) - n, hop)
        S = np.array([np.abs(np.fft.rfft(x[i:i + n] * np.hanning(n), nfft)) for i in frames])
        freqs = np.fft.rfftfreq(nfft, 1.0 / sr)
        fig, ax = plt.subplots(figsize=(12, 5))
        ax.imshow(20 * np.log10(S.T + 1e-9), origin="lower", aspect="auto",
                  extent=[args.t0, t1, 0, freqs[-1]], vmin=-90, vmax=-10, cmap="magma")
        ts = [r["t"] for r in rows if r["tonal"]]
        ax.plot(ts, [r["f0"] for r in rows if r["tonal"]], "c.", ms=3, label="f0")
        ax.set_ylim(0, 6000)
        ax.set_xlabel("time (s)")
        ax.set_ylabel("Hz")
        ax.set_title(os.path.basename(args.wav))
        ax.legend(loc="upper right")
        fig.tight_layout()
        fig.savefig(args.plot, dpi=110)
        print(f"wrote {args.plot}")
    return 0


def average_spectrum(x, sr, t0, t1, win_s=0.1):
    """Mean magnitude spectrum (dB) over windows between t0 and t1."""
    specs = []
    t = t0
    while t + win_s <= t1:
        freqs, spec = frame_spectrum(x, sr, t, win_s)
        if freqs is None:
            break
        specs.append(spec)
        t += win_s / 2
    return freqs, 20 * np.log10(np.mean(specs, axis=0) + 1e-9)


def plot_spectra(wav, windows, out, f_max=6000.0):
    """windows: list of (label, t0, t1); one line per window, offset for clarity."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    x, sr = read_wav(wav)
    fig, axes = plt.subplots(len(windows), 1, figsize=(12, 2.6 * len(windows)), sharex=True)
    if len(windows) == 1:
        axes = [axes]
    for ax, (label, t0, t1) in zip(axes, windows):
        freqs, db = average_spectrum(x, sr, t0, t1)
        m = freqs <= f_max
        ax.plot(freqs[m], db[m], lw=0.8)
        top = db[m].max()
        ax.set_ylim(top - 70, top + 5)
        # mark the strongest peaks above 150 Hz
        d = db[m]
        idx = [i for i in range(2, len(d) - 2) if d[i] > d[i - 1] and d[i] >= d[i + 1] and d[i] > top - 40 and freqs[i] > 150]
        idx = sorted(idx, key=lambda i: -d[i])[:6]
        for i in sorted(idx):
            ax.annotate(f"{freqs[i]:.0f}", (freqs[i], d[i]), textcoords="offset points", xytext=(0, 4),
                        ha="center", fontsize=8)
        ax.set_ylabel("dB")
        ax.set_title(f"{label}: {t0:.1f} to {t1:.1f} s", fontsize=10, loc="left")
        ax.grid(alpha=0.3)
    axes[-1].set_xlabel("Hz")
    fig.tight_layout()
    fig.savefig(out, dpi=110)
    return out


if __name__ == "__main__" and "--spectra" in sys.argv:
    # python analysis/spectrum.py REC.wav --spectra "label:t0-t1" ... --out out.png
    a = sys.argv
    wav = a[1]
    wins = []
    for s in a[a.index("--spectra") + 1:]:
        if s == "--out":
            break
        label, rng = s.split(":")
        t0, t1 = (float(v) for v in rng.split("-"))
        wins.append((label, t0, t1))
    out = a[a.index("--out") + 1]
    print("wrote", plot_spectra(wav, wins, out))
    sys.exit(0)

if __name__ == "__main__":
    sys.exit(main())
