"""reed.py: the same bore driven by a single reed instead of a fipple.

A reed is a pressure-controlled valve at a closed end: the instrument plays
near the MAXIMA of the input impedance seen by the reed, not the minima of
mouth-plus-bore that a jet drives.  A cylinder so driven is a clarinet: it
sounds about an octave below the same tube blown as a whistle, its even
harmonics are weak, and it overblows a twelfth.  The mouthpiece replaces the
head: from the socket plane (26 mm below where the labium was) to the reed
tip it is modelled as a closed cylinder of the bore's diameter and an
effective length that stands in for the chamber, the window and the reed's
own compliance (a guess, calibrated by the first print, like the whistle's
mouth correction).

    python sim/reed.py           the scale the whistle body's holes give under a reed
"""
import argparse
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bore1d  # noqa: E402
import voice  # noqa: E402

NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def nearest_note(f, a4=440.0):
    m = 69 + 12 * math.log2(f / a4)
    n = int(round(m))
    return f"{NAMES[n % 12]}{n // 12 - 1}", 100.0 * (m - n)


class ReedFlute(voice.VoiceFlute):
    """VoiceFlute with the mouthpiece as a closed cylinder of ``mouthpiece_mm``
    effective length above the labium plane (x = 0)."""

    def __init__(self, *args, mouthpiece_mm=50.0, **kw):
        super().__init__(*args, **kw)
        self.mouthpiece = mouthpiece_mm / 1000.0

    def reed_impedance(self, f, open_holes):
        w = 2.0 * math.pi * np.asarray(f, float)
        zb = self.bore_impedance(f, open_holes)
        A, B, C, D = bore1d.cylinder(w, self.mouthpiece, self.a, self.c, self.rho)
        return (A * zb + B) / (C * zb + D)

    def reed_resonances(self, open_holes, f_lo=150.0, f_hi=3000.0, step=1.0):
        f = np.arange(f_lo, f_hi, step)
        g = np.abs(self.reed_impedance(f, open_holes))
        out = []
        for i in range(1, len(f) - 1):
            if g[i] > g[i - 1] and g[i] >= g[i + 1]:
                y0, y1, y2 = g[i - 1], g[i], g[i + 1]
                denom = y0 - 2.0 * y1 + y2
                shift = 0.5 * (y0 - y2) / denom if denom != 0 else 0.0
                out.append(f[i] + shift * step)
        return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", default=os.path.join(bore1d.DESIGN_DIR, "recorder_baseline.json"))
    ap.add_argument("--mouthpiece", type=float, default=50.0, help="effective closed length above the labium plane, mm")
    args = ap.parse_args(argv)
    with open(args.base) as fh:
        base = json.load(fh)
    holes = [(h["x_from_labium_mm"], h["d_mm"]) for h in base["holes"]]
    fl = ReedFlute(base["bore_d_mm"], base["wall_mm"], base["length_labium_to_foot_mm"], holes,
                   base["mouth_corr_mm"], base["temp_c"], mouthpiece_mm=args.mouthpiece)
    n = len(holes)
    print(f"reed on the whistle body, mouthpiece {args.mouthpiece:.0f} mm effective: "
          f"fingering -> first register (nearest note, cents), second register, ratio")
    for k in range(n + 1):
        o = set(range(n - k, n))
        r = fl.reed_resonances(o)
        f1, f2 = r[0], (r[1] if len(r) > 1 else float("nan"))
        n1, c1 = nearest_note(f1)
        n2, c2 = nearest_note(f2)
        print(f"  {k} holes open: {f1:7.1f} Hz {n1:4s} {c1:+5.0f} | {f2:7.1f} Hz {n2:4s} {c2:+5.0f} | f2/f1 = {f2 / f1:.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
