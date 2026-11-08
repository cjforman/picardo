"""voice.py: the phase 2 voice sections on the 1D model.

The baseline instrument is head + a 72 mm voice section + body (the body is
shortened by the section's length, so labium to foot stays 263.2 mm).  Three
sections are compared:

  A  straight control: a plain tube.
  B  tuned stub: a closed side branch parallel to the bore, joined to it by a
     radial neck near the section's top, tuned to the third harmonic of D5.
     It is a quarter-wave notch: an acoustic short circuit at the junction at
     its resonance, which the bore cannot then sustain.
  C  compact bulge: the bore widened to 20 mm over a length chosen to hold
     the same air volume as B's stub, 45 degree cones at both ends, centred
     where B joins.  Every dimension is well under a quarter wavelength of
     the harmonics of interest, so it should shift the pitch like B and
     change nothing else.

The model: bore1d's lossy cylinders and Keefe tone holes, plus a side-branch
junction (series term as for a closed hole, shunt = neck + stub, closed) and
a stepped-radius region for the bulge.  "Harmonic support" is the admittance
the jet sees at n times the playing frequency, 1 / |Z_mouth + Z_bore|, in dB
relative to section A: a passive proxy for how much of harmonic n the bore
will amplify.  It ignores the jet's own nonlinearity, which is the same for
all three sections.

    python sim/voice.py            size B and C, print the tables, write design/voice_sections.json
"""
import argparse
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bore1d  # noqa: E402

DESIGN_DIR = bore1d.DESIGN_DIR


def side_branch(w, a, b, t_neck, b_stub, l_stub, c, rho):
    """T-junction for a closed stub of radius ``b_stub`` and length ``l_stub``
    reached through a radial neck of radius ``b`` and length ``t_neck``.
    The neck's bore-side end correction is 0.6 b; the neck meets the stub
    end-on, so the stub length is measured from the neck's axis."""
    k = w / c
    d = b / a
    zc = rho * c / (math.pi * a * a)
    neck = bore1d.cylinder(w, t_neck + 0.6 * b, b, c, rho)
    stub = bore1d.cylinder(w, l_stub, b_stub, c, rho)
    A, B, C, D = bore1d.mat_mul(neck, stub)
    zl = 1e12                                               # rigid end
    zs = (A * zl + B) / (C * zl + D)
    ta = -0.47 * b * d ** 4 / (1.0 / math.tanh(1.84 * t_neck / b) + 0.62 * d * d + 0.64 * d)
    za = 1j * zc * k * ta
    n = len(w)
    one, zero = np.ones(n, complex), np.zeros(n, complex)
    series = (one, za / 2.0, zero, one)
    shunt = (one, zero, 1.0 / zs, one)
    return bore1d.mat_mul(bore1d.mat_mul(series, shunt), series)


def stub_resonance(b, t_neck, b_stub, l_stub, c, rho, f_lo=500.0, f_hi=6000.0):
    """First minimum of |Z_shunt| of the neck + closed stub."""
    f = np.arange(f_lo, f_hi, 2.0)
    w = 2 * math.pi * f
    neck = bore1d.cylinder(w, t_neck + 0.6 * b, b, c, rho)
    stub = bore1d.cylinder(w, l_stub, b_stub, c, rho)
    A, B, C, D = bore1d.mat_mul(neck, stub)
    zs = np.abs((A * 1e12 + B) / (C * 1e12 + D))
    i = int(np.argmin(zs))
    return float(f[i])


class VoiceFlute(bore1d.Flute):
    """bore1d.Flute with an optional side branch and an optional bulge.
    ``branch`` = (x_mm, neck_d_mm, neck_t_mm, stub_d_mm, stub_len_mm);
    ``bulge`` = (x_centre_mm, cyl_len_mm, d_mm, cone_len_mm).  All x from the
    labium edge."""

    def __init__(self, *args, branch=None, bulge=None, **kw):
        super().__init__(*args, **kw)
        self.branch = branch
        self.bulge = bulge

    def _radius_steps(self):
        """The bulge as a list of (x_start_m, x_end_m, radius_m) with each cone
        as four steps; empty when there is no bulge."""
        if not self.bulge:
            return []
        xc, lc, d, cone = (v / 1000.0 for v in self.bulge)
        r2 = d / 2.0
        steps = []
        n = 4
        for i in range(n):                                   # entry cone, widening
            x0 = xc - lc / 2 - cone + cone * i / n
            r = self.a + (r2 - self.a) * (i + 0.5) / n
            steps.append((x0, x0 + cone / n, r))
        steps.append((xc - lc / 2, xc + lc / 2, r2))
        for i in range(n):                                   # exit cone, narrowing
            x0 = xc + lc / 2 + cone * i / n
            r = r2 - (r2 - self.a) * (i + 0.5) / n
            steps.append((x0, x0 + cone / n, r))
        return steps

    def bore_impedance(self, f, open_holes):
        (A, B, C, D), zl = self.bore_chain(f, open_holes)
        return (A * zl + B) / (C * zl + D)

    def bore_chain(self, f, open_holes):
        """The chain matrix from the labium plane to the foot and the foot's
        radiation load: ((A, B, C, D), zl), so that the foot flow is
        U_foot = U_labium / (C zl + D)."""
        w = 2.0 * math.pi * np.asarray(f, float)
        events = [(xh, "hole", i) for i, (xh, b) in enumerate(self.holes)]
        if self.branch:
            events.append((self.branch[0] / 1000.0, "branch", None))
        steps = self._radius_steps()
        for x0, x1, r in steps:
            events.append((x0, "radius", r))
            events.append((x1, "radius", self.a))
        events.sort(key=lambda e: e[0])
        m = bore1d.identity(len(w))
        x, radius = 0.0, self.a
        for xe, kind, arg in events:
            if xe > x:
                m = bore1d.mat_mul(m, bore1d.cylinder(w, xe - x, radius, self.c, self.rho))
                x = xe
            if kind == "hole":
                b = self.holes[arg][1]
                m = bore1d.mat_mul(m, bore1d.tone_hole(w, radius, b, self.t, arg in open_holes, self.c, self.rho))
            elif kind == "branch":
                _, neck_d, neck_t, stub_d, stub_len = self.branch
                m = bore1d.mat_mul(m, side_branch(w, radius, neck_d / 2000.0, neck_t / 1000.0,
                                                  stub_d / 2000.0, stub_len / 1000.0, self.c, self.rho))
            elif kind == "radius":
                radius = arg
        m = bore1d.mat_mul(m, bore1d.cylinder(w, self.length - x, self.a, self.c, self.rho))
        zl = bore1d.radiation_unflanged(w, self.a, self.c, self.rho)
        return m, zl

    def admittance_db(self, f, open_holes):
        """20 log10 of the admittance the jet sees, 1/|Z_mouth + Z_bore|."""
        z = np.abs(self.mouth_impedance(f) + self.bore_impedance(f, open_holes))
        return -20.0 * np.log10(z)


def bulge_volume_mm3(a_mm, lc, d, cone):
    r2 = d / 2.0
    cyl = math.pi * (r2 ** 2 - a_mm ** 2) * lc
    frustum = math.pi * cone / 3.0 * (r2 ** 2 + r2 * a_mm + a_mm ** 2) - math.pi * a_mm ** 2 * cone
    return cyl + 2 * frustum


def design(base, section_mm, junction_from_top_mm, neck_d, neck_t, stub_d, bulge_d, bulge_cone,
           harmonic=3, log=print):
    bore_d, wall = base["bore_d_mm"], base["wall_mm"]
    holes = [(h["x_from_labium_mm"], h["d_mm"]) for h in base["holes"]]
    length = base["length_labium_to_foot_mm"]
    mouth, temp = base["mouth_corr_mm"], base["temp_c"]
    head_bore = 26.0
    x_junction = head_bore + junction_from_top_mm           # from the labium

    def make(branch=None, bulge=None):
        return VoiceFlute(bore_d, wall, length, holes, mouth, temp, branch=branch, bulge=bulge)

    n_holes = len(holes)
    fl_a = make()
    f_d5 = fl_a.first(set())
    target = harmonic * f_d5
    stub_len = bore1d.bisect(lambda L: stub_resonance(neck_d / 2000.0, neck_t / 1000.0, stub_d / 2000.0,
                                                      L / 1000.0, fl_a.c, fl_a.rho),
                             20.0, 120.0, target, tol=0.02)
    log(f"D5 plays at {f_d5:.1f} Hz; stub tuned to harmonic {harmonic} = {target:.0f} Hz: "
        f"{stub_len:.1f} mm from the neck axis (stub {stub_d} mm, neck {neck_d} x {neck_t} mm)")
    v_stub = math.pi * (stub_d / 2) ** 2 * stub_len + math.pi * (neck_d / 2) ** 2 * neck_t
    a_mm = bore_d / 2
    lc = bore1d.bisect(lambda L: bulge_volume_mm3(a_mm, L, bulge_d, bulge_cone), 0.5, 60.0, v_stub, tol=0.01)
    log(f"stub + neck volume {v_stub / 1000:.2f} cm3 -> bulge {bulge_d} mm bore, {lc:.1f} mm cylinder "
        f"+ 2 x {bulge_cone} mm cones, centred {x_junction:.0f} mm from the labium")

    branch = (x_junction, neck_d, neck_t, stub_d, stub_len)
    bulge = (x_junction, lc, bulge_d, bulge_cone)
    flutes = {"A": fl_a, "B": make(branch=branch), "C": make(bulge=bulge)}

    rows = []
    log("")
    log("note   f1 A     B cents  C cents   f2 A    B cents  C cents | harmonic support B-A, C-A (dB) at 1..6 f1")
    for k in range(n_holes + 1):
        open_set = set(range(n_holes - k, n_holes))
        res = {s: fl.resonances(open_set) for s, fl in flutes.items()}
        f1a, f2a = res["A"][0], res["A"][1]
        f1 = {s: r[0] for s, r in res.items()}
        f2 = {s: (r[1] if len(r) > 1 else float("nan")) for s, r in res.items()}
        # support of harmonic n at each section's OWN playing frequency: the
        # player sounds the note where that section resonates
        db = {s: flutes[s].admittance_db(np.array([n * f1[s] for n in range(1, 7)]), open_set)
              for s in flutes}
        db_b = db["B"] - db["A"]
        db_c = db["C"] - db["A"]
        row = {"note": bore1d.NOTE_NAMES[k], "f1_A": f1a,
               "f1_B_cents": bore1d.cents(f1["B"], f1a), "f1_C_cents": bore1d.cents(f1["C"], f1a),
               "f2_A": f2a, "f2_B_cents": bore1d.cents(f2["B"], f2a), "f2_C_cents": bore1d.cents(f2["C"], f2a),
               "support_B_minus_A_db": [float(v) for v in db_b], "support_C_minus_A_db": [float(v) for v in db_c]}
        rows.append(row)
        log(f"{row['note']:4s} {f1a:7.1f} {row['f1_B_cents']:+7.1f} {row['f1_C_cents']:+7.1f}  "
            f"{f2a:7.1f} {row['f2_B_cents']:+7.1f} {row['f2_C_cents']:+7.1f} | "
            + " ".join(f"{b:+5.1f}/{c:+5.1f}" for b, c in zip(db_b, db_c)))
    return {
        "section_mm": section_mm, "head_bore_mm": head_bore,
        "junction_from_section_top_mm": junction_from_top_mm, "junction_from_labium_mm": x_junction,
        "stub": {"d_mm": stub_d, "len_from_neck_axis_mm": stub_len, "neck_d_mm": neck_d, "neck_t_mm": neck_t,
                 "target_hz": target, "harmonic_of_D5": harmonic, "volume_cm3": v_stub / 1000},
        "bulge": {"d_mm": bulge_d, "cyl_len_mm": lc, "cone_mm": bulge_cone},
        "body_len_mm": length - head_bore - section_mm + 14.0,
        "notes": rows,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", default=os.path.join(DESIGN_DIR, "recorder_baseline.json"))
    ap.add_argument("--section", type=float, default=72.0, help="voice section bore length, mm")
    ap.add_argument("--junction", type=float, default=8.0, help="neck axis below the section's top shoulder, mm")
    ap.add_argument("--neck", default="4,2", help="neck diameter, length (the shared wall), mm")
    ap.add_argument("--stub-d", type=float, default=4.0)
    ap.add_argument("--bulge-d", type=float, default=17.0)
    ap.add_argument("--cone", type=float, default=1.75, help="bulge cone length, (bulge_d - bore_d) / 2 for 45 degrees")
    ap.add_argument("--harmonic", type=int, default=3)
    ap.add_argument("--out", default=os.path.join(DESIGN_DIR, "voice_sections.json"))
    args = ap.parse_args(argv)
    with open(args.base) as fh:
        base = json.load(fh)
    neck_d, neck_t = (float(s) for s in args.neck.split(","))
    d = design(base, args.section, args.junction, neck_d, neck_t, args.stub_d, args.bulge_d, args.cone,
               args.harmonic)
    with open(args.out, "w") as fh:
        json.dump(d, fh, indent=1)
    print(f"\nbody length with the section in place: {d['body_len_mm']:.1f} mm\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
