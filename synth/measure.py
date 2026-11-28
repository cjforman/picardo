"""measure.py: harmonic levels of the long D5 on the three voice sections, from
the 2026-10-30 recordings (the project data folder, `recordings/*.wav`), the same way the
synth's output is measured (analysis/spectrum.py: mean magnitude spectrum of
0.1 s Hann frames, harmonic peaks re the fundamental).

The windows are the long all-closed D of each take, found with
`python analysis/spectrum.py REC.wav --segments --step 0.1`: the 5 s note
after the overblown D' in each pass of the protocol.  Within a window the
level is taken over 0.5 s sub-windows too, and the spread of those and of
the two takes is the measurement's own uncertainty.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "analysis"))
from spectrum import average_spectrum, harmonics_db, hps_f0, read_wav  # noqa: E402

RECORDINGS = r"D:\OneDrive\work\Org\Forman\projects\Active\Picardo\recordings"

LONG_D = {
    "straight": ("Head_straight_holes.wav", [(62.0, 72.7), (131.3, 138.4)]),
    "stub": ("head_stub_holes.wav", [(49.9, 55.4), (118.9, 127.9)]),
    "bulge": ("head_bulge_holes.wav", [(59.4, 69.2), (134.3, 143.1)]),
}

N_HARM = 6


def levels(x, sr, t0, t1, n=N_HARM):
    """(f0, harmonic levels dB re the fundamental, harmonics 1..n) of the mean
    spectrum between t0 and t1."""
    freqs, db = average_spectrum(x, sr, t0, t1)
    lin = 10 ** (db / 20)
    f0 = hps_f0(freqs, lin, f_lo=300.0)
    h, _ = harmonics_db(freqs, lin, f0, n=n)
    return f0, np.array(h)


def levels_pair(xa, xb, sr, t0, t1, n=N_HARM):
    """levels() of the power sum of two signals' mean spectra (the window and
    foot radiation of a synth render)."""
    fa, da = average_spectrum(xa, sr, t0, t1)
    _, db_ = average_spectrum(xb, sr, t0, t1)
    lin = np.sqrt(10 ** (da / 10) + 10 ** (db_ / 10))
    f0 = hps_f0(fa, lin, f_lo=300.0)
    h, _ = harmonics_db(fa, lin, f0, n=n)
    return f0, np.array(h)


def measured(section, sub_s=0.5):
    """Mean over takes, and the spread (min, max) over takes and 0.5 s
    sub-windows, of the harmonic levels of the long D5."""
    wav, windows = LONG_D[section]
    x, sr = read_wav(os.path.join(RECORDINGS, wav))
    takes, subs, f0s = [], [], []
    for t0, t1 in windows:
        f0, h = levels(x, sr, t0, t1)
        takes.append(h)
        f0s.append(f0)
        for s in np.arange(t0, t1 - sub_s + 1e-9, sub_s):
            subs.append(levels(x, sr, s, s + sub_s)[1])
    takes, subs = np.array(takes), np.array(subs)
    allh = np.vstack([takes, subs])
    return {"section": section, "f0": f0s, "takes": takes, "mean": takes.mean(axis=0),
            "lo": np.nanpercentile(allh, 10, axis=0), "hi": np.nanpercentile(allh, 90, axis=0)}


if __name__ == "__main__":
    for s in LONG_D:
        m = measured(s)
        print(f"{s:9s} f0 " + ", ".join(f"{f:.1f}" for f in m["f0"]) + " Hz")
        for t in m["takes"]:
            print("   take  " + " ".join(f"{v:6.1f}" for v in t[1:]))
        print("   mean  " + " ".join(f"{v:6.1f}" for v in m["mean"][1:]))
        print("   p10   " + " ".join(f"{v:6.1f}" for v in m["lo"][1:]))
        print("   p90   " + " ".join(f"{v:6.1f}" for v in m["hi"][1:]))
