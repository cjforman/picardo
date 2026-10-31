"""bore1d.py: a one-dimensional transfer-matrix model of a cylindrical fipple
flute (whistle, recorder) with tone holes, used to place the holes.

The bore is a chain of lossy plane-wave segments (Keefe's viscothermal
approximation) joined by tone-hole T-junctions (Keefe 1990 / Nederveen
series and shunt lengths), terminated at the foot by the radiation impedance
of an unflanged pipe.  The fipple end is the open mouth: a series inertance
whose length is the mouth end correction, plus a small radiation resistance.
A flue instrument plays near the series resonances of mouth plus bore, i.e.
the minima of |Z_mouth + Z_bore|, which for a plain tube reduce to the modes
of a pipe open at both ends with end corrections.  The jet pulls the pitch a
little above these passive resonances as the player blows harder; the player
corrects for it, and this model does not.

The one number in here that is a guess is the mouth end correction; the
formula for an aperture gives about 27 mm for the geometry below, a
commercial D whistle's dimensions imply about 22 mm.  Phase 1's tuning
measurement calibrates it; everything else is standard.

Units: mm and Hz at the interface, SI inside.

    python sim/bore1d.py design           place the six holes, print the table,
                                          write design/recorder_baseline.json
    python sim/bore1d.py modes            modes of the plain tube (sanity check)

Run with a conda env on PATH (numpy only).
"""
import argparse
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DESIGN_DIR = os.path.join(os.path.dirname(HERE), "design")

ETA = 1.85e-5           # air viscosity, Pa s
CENT = 1200.0 / math.log(2.0)


def sound_speed(temp_c):
    return 331.3 * math.sqrt(1.0 + temp_c / 273.15)


def air_density(temp_c):
    return 1.2929 * 273.15 / (273.15 + temp_c)


def cents(f, f_ref):
    return CENT * math.log(f / f_ref)


# ---- two-port building blocks ---------------------------------------------------
# A two-port is (A, B, C, D) arrays over frequency with [p_in, U_in] = M [p_out, U_out].

def mat_mul(m1, m2):
    a1, b1, c1, d1 = m1
    a2, b2, c2, d2 = m2
    return (a1 * a2 + b1 * c2, a1 * b2 + b1 * d2, c1 * a2 + d1 * c2, c1 * b2 + d1 * d2)


def identity(n):
    one, zero = np.ones(n, complex), np.zeros(n, complex)
    return (one, zero, zero, one)


def cylinder(w, length, a, c, rho):
    """Lossy cylinder of length ``length`` and radius ``a`` (metres)."""
    k = w / c
    rv = a * np.sqrt(rho * w / ETA)
    vp = c / (1.0 + 1.045 / rv)
    alpha = k * 1.045 / rv
    gamma = alpha + 1j * w / vp
    zc = rho * c / (math.pi * a * a)
    ch, sh = np.cosh(gamma * length), np.sinh(gamma * length)
    return (ch, zc * sh, sh / zc, ch)


def tone_hole(w, a, b, t, is_open, c, rho):
    """T-junction of a side hole of radius ``b`` through a wall ``t`` thick, in a
    bore of radius ``a``.  Keefe 1990 / Nederveen 1998 lengths; the open-hole
    shunt is a short pipe with its end corrections, radiating."""
    k = w / c
    d = b / a
    zc = rho * c / (math.pi * a * a)
    zch = rho * c / (math.pi * b * b)
    if is_open:
        te = t + b * (1.40 - 0.58 * d * d)              # inner + outer end corrections
        zs = zch * (1j * np.tan(k * te) + 0.25 * (k * b) ** 2)
        ta = -0.47 * b * d ** 4 / (math.tanh(1.84 * t / b) + 0.62 * d * d + 0.64 * d)
    else:
        tc = t + b * d * (1.0 + 0.207 * d ** 3) / 8.0   # matching volume
        zs = -1j * zch / np.tan(k * tc)
        ta = -0.47 * b * d ** 4 / (1.0 / math.tanh(1.84 * t / b) + 0.62 * d * d + 0.64 * d)
    za = 1j * zc * k * ta
    n = len(w)
    one, zero = np.ones(n, complex), np.zeros(n, complex)
    series = (one, za / 2.0, zero, one)
    shunt = (one, zero, 1.0 / zs, one)
    return mat_mul(mat_mul(series, shunt), series)


def radiation_unflanged(w, a, c, rho):
    k = w / c
    zc = rho * c / (math.pi * a * a)
    return zc * (0.25 * (k * a) ** 2 + 1j * 0.6133 * k * a)


# ---- the instrument ----------------------------------------------------------------

class Flute:
    """A cylindrical fipple flute.  ``holes`` is a list of (x_mm, d_mm) measured
    from the labium plane toward the foot; ``length_mm`` is labium to foot."""

    def __init__(self, bore_d_mm, wall_mm, length_mm, holes=(), mouth_corr_mm=22.0,
                 temp_c=25.0):
        self.a = bore_d_mm / 2000.0
        self.t = wall_mm / 1000.0
        self.length = length_mm / 1000.0
        self.holes = [(x / 1000.0, d / 2000.0) for x, d in holes]
        self.mouth_corr = mouth_corr_mm / 1000.0
        self.c = sound_speed(temp_c)
        self.rho = air_density(temp_c)

    def bore_impedance(self, f, open_holes):
        """Input impedance at the labium plane looking toward the foot.
        ``open_holes`` is a set of hole indices (0 = nearest the labium)."""
        w = 2.0 * math.pi * np.asarray(f, float)
        m = identity(len(w))
        x = 0.0
        for i, (xh, b) in enumerate(self.holes):
            m = mat_mul(m, cylinder(w, xh - x, self.a, self.c, self.rho))
            m = mat_mul(m, tone_hole(w, self.a, b, self.t, i in open_holes, self.c, self.rho))
            x = xh
        m = mat_mul(m, cylinder(w, self.length - x, self.a, self.c, self.rho))
        zl = radiation_unflanged(w, self.a, self.c, self.rho)
        A, B, C, D = m
        return (A * zl + B) / (C * zl + D)

    def mouth_impedance(self, f):
        w = 2.0 * math.pi * np.asarray(f, float)
        k = w / self.c
        zc = self.rho * self.c / (math.pi * self.a * self.a)
        return zc * (1j * k * self.mouth_corr + 0.5 * (k * self.a) ** 2)

    def resonances(self, open_holes, f_lo=250.0, f_hi=3000.0, step=1.0):
        """Playing frequencies: minima of |Z_mouth + Z_bore|, refined parabolically."""
        f = np.arange(f_lo, f_hi, step)
        g = np.abs(self.mouth_impedance(f) + self.bore_impedance(f, open_holes))
        out = []
        for i in range(1, len(f) - 1):
            if g[i] < g[i - 1] and g[i] <= g[i + 1]:
                y0, y1, y2 = g[i - 1], g[i], g[i + 1]
                denom = y0 - 2.0 * y1 + y2
                shift = 0.5 * (y0 - y2) / denom if denom != 0 else 0.0
                out.append(f[i] + shift * step)
        return out

    def first(self, open_holes):
        r = self.resonances(open_holes)
        if not r:
            raise RuntimeError("no resonance found")
        return r[0]


# ---- design: place the holes --------------------------------------------------------

NOTE_NAMES = ["D5", "E5", "F#5", "G5", "A5", "B5", "C#6"]
MIDI = [74, 76, 78, 79, 81, 83, 85]


def note_freq(midi, a4=440.0):
    return a4 * 2.0 ** ((midi - 69) / 12.0)


def bisect(fun, lo, hi, target, tol=1e-3, it=60):
    """Solve fun(x) = target for a monotone fun on [lo, hi] (either direction)."""
    flo, fhi = fun(lo) - target, fun(hi) - target
    if flo * fhi > 0:
        raise RuntimeError(f"no root in [{lo}, {hi}]: {flo + target:.1f}, {fhi + target:.1f}")
    for _ in range(it):
        mid = 0.5 * (lo + hi)
        fm = fun(mid) - target
        if abs(hi - lo) < tol:
            return mid
        if fm * flo > 0:
            lo, flo = mid, fm
        else:
            hi, fhi = mid, fm
    return 0.5 * (lo + hi)


def design(bore_d_mm, wall_mm, hole_d_mm, mouth_corr_mm, temp_c, a4=440.0, rounds=3, log=print):
    """Six-hole D-major fipple flute: bore length and hole positions from the labium."""
    targets = [note_freq(m, a4) for m in MIDI]
    n_holes = 6
    holes = []                                   # (x_mm, d_mm), index 0 nearest the labium

    def make(length_mm, hs):
        return Flute(bore_d_mm, wall_mm, length_mm, hs, mouth_corr_mm, temp_c)

    length_mm = bisect(lambda L: make(L, []).first(set()), 150.0, 400.0, targets[0], tol=0.01)
    log(f"plain tube for {NOTE_NAMES[0]} ({targets[0]:.2f} Hz): labium to foot {length_mm:.1f} mm")

    for rnd in range(rounds):
        # place from the foot upward: hole 5 (nearest the foot) opens first.
        # The closed holes above the one being placed lower the note by 10 to
        # 20 cents (their cavities add compliance), so from the second round on
        # they are in the model at the previous round's positions.
        new = [None] * n_holes
        for i in range(n_holes - 1, -1, -1):
            placed = [h for h in new if h is not None]       # holes below i, already placed
            above = holes[:i] if holes else []               # closed holes above, last round
            upper = placed[0][0] - 1.5 * hole_d_mm[i] if placed else length_mm - 15.0

            def f_of_x(x, i=i, placed=placed, above=above):
                hs = above + [(x, hole_d_mm[i])] + placed
                return make(length_mm, hs).first(set(range(len(above), len(hs))))

            # f(x) is not monotone: a hole near the mouth (a pressure node) does
            # nothing, so walk up from the foot end until the pitch overshoots
            # the target, then bisect in that bracket
            target = targets[n_holes - i]
            lo = upper
            while f_of_x(lo) < target:
                lo -= 5.0
                if lo < 10.0:
                    raise RuntimeError(f"hole {i + 1} cannot reach {target:.1f} Hz; enlarge it")
            x = bisect(f_of_x, lo, lo + 5.0, target, tol=0.01)
            new[i] = (x, hole_d_mm[i])
        holes = new
        # closed holes add a little compliance: re-solve the length for the all-closed note
        length_mm = bisect(lambda L: make(L, holes).first(set()), 150.0, 400.0, targets[0], tol=0.01)
        log(f"round {rnd + 1}: length {length_mm:.2f} mm, holes from labium "
            + ", ".join(f"{x:.1f}" for x, _ in holes))

    flute = make(length_mm, holes)
    rows = []
    for k in range(n_holes + 1):
        open_set = set(range(n_holes - k, n_holes))
        res = flute.resonances(open_set)
        f1, f2 = res[0], (res[1] if len(res) > 1 else float("nan"))
        rows.append({
            "note": NOTE_NAMES[k], "target_hz": targets[k], "open_holes": sorted(h + 1 for h in open_set),
            "f1_hz": f1, "f1_cents": cents(f1, targets[k]),
            "f2_hz": f2, "f2_cents_from_octave": cents(f2, 2 * targets[k]) if f2 == f2 else None,
        })
    return {
        "bore_d_mm": bore_d_mm, "wall_mm": wall_mm, "temp_c": temp_c, "a4_hz": a4,
        "sound_speed_m_s": flute.c, "mouth_corr_mm": mouth_corr_mm,
        "length_labium_to_foot_mm": length_mm,
        "holes": [{"n": i + 1, "x_from_labium_mm": x, "x_from_foot_mm": length_mm - x, "d_mm": d}
                  for i, (x, d) in enumerate(holes)],
        "notes": rows,
    }


def print_design(d, log=print):
    log("")
    log(f"bore {d['bore_d_mm']} mm, wall {d['wall_mm']} mm, c = {d['sound_speed_m_s']:.1f} m/s at "
        f"{d['temp_c']} C, mouth correction {d['mouth_corr_mm']} mm")
    log(f"labium to foot: {d['length_labium_to_foot_mm']:.1f} mm")
    log("hole  d_mm  from labium  from foot   gap to next")
    hs = d["holes"]
    for i, h in enumerate(hs):
        gap = hs[i + 1]["x_from_labium_mm"] - h["x_from_labium_mm"] if i + 1 < len(hs) else float("nan")
        log(f"  {h['n']}   {h['d_mm']:4.1f}   {h['x_from_labium_mm']:7.1f}     {h['x_from_foot_mm']:7.1f}     {gap:6.1f}")
    log("note   target    f1     cents    f2      cents from 2*target")
    for r in d["notes"]:
        f2c = f"{r['f2_cents_from_octave']:+6.0f}" if r["f2_cents_from_octave"] is not None else "   n/a"
        log(f"{r['note']:4s} {r['target_hz']:8.1f} {r['f1_hz']:7.1f} {r['f1_cents']:+6.1f} {r['f2_hz']:8.1f} {f2c}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=("design", "modes"))
    ap.add_argument("--bore", type=float, default=13.5, help="bore diameter, mm")
    ap.add_argument("--wall", type=float, default=2.75, help="wall thickness at the holes, mm")
    ap.add_argument("--holes", default="6,7,7.5,5,8.5,8", help="six hole diameters, mm, labium end first")
    ap.add_argument("--mouth-corr", type=float, default=22.0, help="mouth end correction, mm")
    ap.add_argument("--temp", type=float, default=25.0, help="air temperature in the bore, C")
    ap.add_argument("--a4", type=float, default=440.0)
    ap.add_argument("--length", type=float, help="modes: labium to foot, mm")
    ap.add_argument("--out", default=os.path.join(DESIGN_DIR, "recorder_baseline.json"))
    args = ap.parse_args(argv)

    if args.action == "modes":
        fl = Flute(args.bore, args.wall, args.length or 270.0, [], args.mouth_corr, args.temp)
        res = fl.resonances(set())
        print(f"plain tube {fl.length * 1000:.1f} mm: " + ", ".join(f"{r:.1f}" for r in res[:5]) + " Hz")
        ideal = fl.c / (2.0 * (fl.length + fl.mouth_corr + 0.6133 * fl.a))
        print(f"open-open pipe with end corrections: {ideal:.1f} Hz fundamental")
        return 0

    hole_d = [float(s) for s in args.holes.split(",")]
    if len(hole_d) != 6:
        ap.error("--holes needs six diameters")
    d = design(args.bore, args.wall, hole_d, args.mouth_corr, args.temp, args.a4)
    print_design(d)
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w") as fh:
        json.dump(d, fh, indent=1)
    print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
