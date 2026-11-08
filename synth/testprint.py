"""testprint.py: the first lips-and-feedback test print, sized and predicted
before it is printed.

    python -m synth.testprint cup         cup mouthpieces on the v3 body: impedance peaks per
                                          fingering, a lip glissando per cup, a lip scale WAV
    python -m synth.testprint feedback    closed (and open) side tubes on a voice section:
                                          sweep of tube position, length and blowing pressure
    python -m synth.testprint all         both; then design/testprint.json and
                                          synth/out/testprint/predictions.md

Two parts for one plate, both fitting the v3 joints (tenon 16.4 mm, socket
16.6 x 14.5 mm, as 3DParts/voice_sections/voice_sections.scad):

  * cup mouthpieces that take the place of the head.  The lips close the
    bore's top end, so the body plays as a closed-open cylinder: odd modes,
    a fundamental near an octave below the whistle, finger holes working as
    on a cornett.
  * section D, section A with a side spigot into the bore, onto which a
    closed 4 mm tube is fitted (printed, or silicone tube with a plug, cut to
    the lengths below).  The model predicts a jet multiphonic from the side
    tube alone; the windway half of the feedback tube needs a head with a
    port and is left for a later print.

Positions along the bore are from the labium plane, as in the geometry JSON:
section A's bore runs from x = 12 mm (its tenon tip, inside the head's
socket) to x = 84 mm (the body's tenon tip in its socket); a side port can sit
between x = 30 and 80 mm.
"""
import json
import math
import os
import sys
from multiprocessing import Pool

import numpy as np

from . import bore as bore_mod, branches, gallery, instrument, junction, sources

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "out", "testprint")
FS = gallery.FS
RHO, C = gallery.RHO, gallery.C

X_SECTION_TOP = 12.0        # mm from the labium: section A's tenon tip, where a mouthpiece's bore meets it
X_BODY_TOP = 84.0           # the body's tenon tip, for a mouthpiece fitted straight onto the body

# Cup mouthpieces.  The cup is modelled as a cylinder of the rim diameter
# holding the cup volume, then the throat, then a conical backbore out to the
# 13.5 mm bore.  Two cups: a small cornett-like one and a wider, deeper one
# with an open throat (lower popping frequency, easier low notes).
CUPS = {
    "small": {"rim_d_mm": 13.0, "cup_depth_mm": 6.0, "cup_vol_cm3": 0.45, "throat_d_mm": 3.6,
              "throat_mm": 4.0, "backbore_mm": 24.0},
    "wide": {"rim_d_mm": 16.0, "cup_depth_mm": 8.0, "cup_vol_cm3": 0.95, "throat_d_mm": 4.4,
             "throat_mm": 4.0, "backbore_mm": 20.0},
}


def mouthpiece_chain(w, cup, c=C, rho=RHO, steps=12):
    """Chain matrix of the cup, throat and backbore (plane waves, lossy cylinders)."""
    import bore1d                                    # on the path via synth.bore
    a_rim = cup["rim_d_mm"] / 2000.0
    l_cup = cup["cup_vol_cm3"] * 1e-6 / (math.pi * a_rim ** 2)
    a_t = cup["throat_d_mm"] / 2000.0
    m = bore1d.cylinder(w, l_cup, a_rim, c, rho)
    m = bore1d.mat_mul(m, bore1d.cylinder(w, cup["throat_mm"] / 1000.0, a_t, c, rho))
    a_b = 13.5 / 2000.0
    lb = cup["backbore_mm"] / 1000.0
    for k in range(steps):
        a = a_t + (a_b - a_t) * (k + 0.5) / steps
        m = bore1d.mat_mul(m, bore1d.cylinder(w, lb / steps, a, c, rho))
    return m


class CupBore(sources.ClosedEndBore):
    """The v3 body (from ``x0_mm`` on) behind a cup mouthpiece, seen from the lips."""

    def __init__(self, geom, cup, x0_mm=X_SECTION_TOP):
        super().__init__(junction.shifted_geometry(geom, x0_mm), mouthpiece_mm=0.0)
        self.cup = cup
        self.a_mp = cup["rim_d_mm"] / 2000.0
        self.zc = self.rho * self.c / (math.pi * self.a_mp ** 2)

    def _chain(self, f):
        w = 2.0 * math.pi * np.asarray(f, float)
        body, zl = self.body.flute.bore_chain(f, self.body.open_holes)
        return self._mul(mouthpiece_chain(w, self.cup, self.c, self.rho), body), zl

    def peaks(self, f_lo=100.0, f_hi=3000.0, step=0.5):
        """(frequency, |Z| in dB re the rim's Zc) of each impedance maximum."""
        f = np.arange(f_lo, f_hi, step)
        g = np.abs(self.impedance(f))
        i = np.where((g[1:-1] > g[:-2]) & (g[1:-1] >= g[2:]))[0] + 1
        return [(float(f[k]), float(20 * np.log10(g[k] / self.zc))) for k in i]


def popping_hz(cup):
    """The mouthpiece's own Helmholtz resonance (cup volume on throat + backbore)."""
    a_t = cup["throat_d_mm"] / 2000.0
    s_t = math.pi * a_t ** 2
    a_b = 13.5 / 2000.0
    l_eff = cup["throat_mm"] / 1000.0 + cup["backbore_mm"] / 1000.0 * a_t / a_b + 0.85 * a_t
    return C / (2 * math.pi) * math.sqrt(s_t / (cup["cup_vol_cm3"] * 1e-6 * l_eff))


def note_name(f, a4=440.0):
    names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    m = 69 + 12 * math.log2(f / a4)
    n = int(round(m))
    return f"{names[n % 12]}{n // 12 - 1}{(m - n) * 100:+.0f}c"


def spectrum_peaks(x, fs, t0, t1, floor_db=-30.0, f_lo=150.0, f_hi=8000.0):
    """Peaks of a Hann spectrum between t0 and t1 within ``floor_db`` of the largest."""
    seg = np.asarray(x[int(t0 * fs):int(t1 * fs)], float)
    nf = 1 << int(math.ceil(math.log2(len(seg) * 4)))
    sp = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), nf))
    f = np.fft.rfftfreq(nf, 1.0 / fs)
    db = 20 * np.log10(sp / sp.max() + 1e-12)
    m = (f > f_lo) & (f < f_hi)
    i = np.where(m[1:-1] & (db[1:-1] > db[:-2]) & (db[1:-1] >= db[2:]) & (db[1:-1] > floor_db))[0] + 1
    pk = sorted(((float(f[k]), float(db[k])) for k in i), key=lambda t: -t[1])[:10]
    return sorted(pk)


def regime(peaks, tol=0.015):
    """'single' with its f0 if every peak is a harmonic of the lowest strong one,
    else 'multiphonic' with the lowest and the strongest inharmonic peak."""
    if not peaks:
        return {"kind": "silent"}
    strong = [p for p in peaks if p[1] > -20.0]
    f_low = strong[0][0]
    off = [p for p in strong if abs(p[0] / f_low - round(p[0] / f_low)) > tol * max(1.0, p[0] / f_low)]
    if not off:
        return {"kind": "single", "f0": f_low, "note": note_name(f_low)}
    fb, lb = max(off, key=lambda t: t[1])
    la = [p[1] for p in strong if p[0] == f_low][0]
    return {"kind": "multiphonic", "f_low": f_low, "f_low_db": la, "f_other": fb, "f_other_db": lb,
            "notes": f"{note_name(f_low)} + {note_name(fb)}"}


# ---- cups -------------------------------------------------------------------------------

def lip_glide(cb, f_lo=150.0, f_hi=1800.0, dur=8.0, pressure=3500.0):
    """The player's lip resonance glided up exponentially: which frequencies the
    lips lock to (the slots) and over what range of lip tension each holds."""
    n = int(dur * FS)
    fr = f_lo * (f_hi / f_lo) ** (np.arange(n) / n)
    v = sources.PressureValve(FS, kind="sideways", f_r=f_lo)
    out = v.run(cb.reflectance(FS), gallery.env(pressure, dur, attack=0.05), f_r=fr)
    p = out["p"]
    hop, win = int(0.02 * FS), int(0.04 * FS)
    track = []
    for s in range(0, n - win, hop):
        seg = p[s:s + win] - np.mean(p[s:s + win])
        if np.std(seg) < 0.02 * pressure:
            track.append((float(fr[s + win // 2]), 0.0))
            continue
        pk = spectrum_peaks(seg, FS, 0.0, win / FS, floor_db=-15.0, f_lo=80.0)
        track.append((float(fr[s + win // 2]), pk[0][0] if pk else 0.0))
    return out, track


def slots(track, tol=0.01, min_frames=4):
    """Runs of nearly constant sounding frequency in a glide track: (f, lip range)."""
    runs, cur = [], []
    for fr, f in track:
        if f > 0 and cur and abs(f / cur[-1][1] - 1.0) < tol:
            cur.append((fr, f))
        else:
            if len(cur) >= min_frames:
                runs.append(cur)
            cur = [(fr, f)] if f > 0 else []
    if len(cur) >= min_frames:
        runs.append(cur)
    segs = []                                       # runs a few % apart are one glide, not separate slots
    for run in runs:
        if segs and run[0][1] / segs[-1][-1][1] < 1.04 and run[0][1] >= 0.98 * segs[-1][-1][1]:
            segs[-1] += run
        else:
            segs.append(list(run))
    out = []
    for s in segs:
        f = [r[1] for r in s]
        out.append({"f_from": float(min(f)), "f_to": float(max(f)), "lip_from": s[0][0], "lip_to": s[-1][0],
                    "kind": "slot" if max(f) / min(f) < 1.03 else "glide"})
    return out


def cup_report():
    os.makedirs(OUT, exist_ok=True)
    res = {}
    for name, cup in CUPS.items():
        r = {"cup": cup, "popping_hz": popping_hz(cup), "fingerings": {}}
        for mount, x0 in (("section_A+body", X_SECTION_TOP), ("body", X_BODY_TOP)):
            fing = {}
            for note, holes in gallery.SCALE:
                cb = CupBore(gallery.geom("straight", holes), cup, x0)
                fing[note] = cb.peaks()[:6]
            r["fingerings"][mount] = fing
        cb = CupBore(gallery.geom("straight"), cup, X_SECTION_TOP)
        out, track = lip_glide(cb)
        r["glide_slots"] = slots(track)
        audio = gallery.through(out["q"], cb.foot_transfer)
        instrument.write_wav(os.path.join(OUT, f"lips_glide_{name}.wav"), audio, FS)
        res[name] = r
    # a lip scale on the small cup: each fingering on its 1st and 2nd mode
    cup = CUPS["small"]
    parts = []
    for mode in (1, 2):
        for note, holes in gallery.SCALE:
            cb = CupBore(gallery.geom("straight", holes), cup, X_SECTION_TOP)
            f_res = cb.peaks()[mode - 1][0]
            v = sources.PressureValve(FS, kind="sideways", f_r=sources.LIP_TUNE * f_res)
            o = v.run(cb.reflectance(FS), gallery.env(3500.0, 0.4, attack=0.015))
            parts.append(gallery.through(o["q"], cb.foot_transfer))
    instrument.write_wav(os.path.join(OUT, "lips_scale_small.wav"), gallery.concat(parts, 0.04), FS)
    with open(os.path.join(OUT, "cups.json"), "w") as fh:
        json.dump(res, fh, indent=1)
    return res


# ---- feedback section -------------------------------------------------------------------

def _fb_job(job):
    x, length, p_jet, end, gain = job
    tube = branches.FeedbackTube(FS, length=length / 1000.0, diameter=0.004, end=end)
    j = {"x_split_mm": x, "branch_element": tube, "branch_area": tube.s}
    sup = tube if gain else None
    a, ins, out = gallery.jet_note("straight", [], p_jet, 1.6, junction=j, supply_from=sup, gain=gain)
    pk = spectrum_peaks(a, FS, 0.7, 1.5)
    rms = float(np.sqrt(np.mean(np.square(a[int(0.7 * FS):int(1.5 * FS)]))))
    return {"x_mm": x, "length_mm": length, "p_pa": p_jet, "end": end, "gain": gain,
            "db_spl": float(20 * np.log10(rms / 2e-5 + 1e-12)), "peaks": pk, "regime": regime(pk)}, a


FB_X = (34.0, 57.0, 80.0)
FB_L = (60.0, 90.0, 120.0, 160.0)
FB_P = (700.0, 1000.0, 1400.0)


def feedback_jobs():
    jobs = [(x, l, p, "closed", 0.0) for x in FB_X for l in FB_L for p in FB_P]
    jobs += [(57.0, l, 1000.0, "open", 0.0) for l in (90.0, 120.0)]
    jobs += [(57.0, l, p, "closed", 0.0) for l in FB_L_FINE if l not in FB_L for p in FB_P[1:]]
    jobs += [(57.0, 120.0, 1000.0, "closed", g) for g in (0.1, 0.3)]
    jobs += [(None, None, p, "none", 0.0) for p in FB_P]          # the plain Straight, for reference
    return jobs


FB_L_FINE = (60.0, 90.0, 110.0, 120.0, 130.0, 140.0, 150.0, 160.0, 180.0, 200.0, 240.0)


def tube_branch(x, length):
    return {"x_mm": x, "neck_d_mm": 4.0, "neck_t_mm": 2.75, "stub_d_mm": 4.0, "stub_len_mm": length}


def passive_map(xs=(57.0, 80.0), lengths=tuple(range(40, 250, 10))):
    """The side tube's passive effect (standard acoustics, grade S): the jet's
    first two resonances (minima of |Z_mouth + Z_bore|, 300 to 1500 Hz) and how
    deep the first is against the plain bore's, by tube length."""
    def mins(g):
        b = bore_mod.Bore(g)
        f = np.arange(300.0, 1500.0, 0.5)
        z = np.abs(b.mouth_impedance(f) + b.impedance(f))
        i = np.where((z[1:-1] < z[:-2]) & (z[1:-1] <= z[2:]))[0] + 1
        return [(float(f[k]), float(20 * np.log10(z[k]))) for k in i]
    plain = mins(gallery.geom("straight"))
    rows = []
    for x in xs:
        for length in lengths:
            g = gallery.geom("straight")
            g["bore"] = dict(g["bore"], branch=tube_branch(x, float(length)))
            m = mins(g)
            quarter = C / (4.0 * (length + 2.75 + 0.6 * 2.0) / 1000.0)
            rows.append({"x_mm": x, "length_mm": float(length), "quarter_wave_hz": quarter,
                         "minima": [(f, d - plain[0][1]) for f, d in m[:3]]})
    return {"plain": [(f, 0.0) for f, _ in plain[:2]], "rows": rows}


def _fb_or_plain(job):
    if job[0] is None:
        a = gallery.jet_note("straight", [], job[2], 1.6)[0]
        pk = spectrum_peaks(a, FS, 0.7, 1.5)
        rms = float(np.sqrt(np.mean(np.square(a[int(0.7 * FS):int(1.5 * FS)]))))
        return {"x_mm": None, "length_mm": None, "p_pa": job[2], "end": "none", "gain": 0.0,
                "db_spl": float(20 * np.log10(rms / 2e-5 + 1e-12)), "peaks": pk, "regime": regime(pk)}, a
    return _fb_job(job)


def feedback_report():
    os.makedirs(OUT, exist_ok=True)
    jobs = feedback_jobs()
    with Pool(os.cpu_count() or 4) as pool:
        results = pool.map(_fb_or_plain, jobs)
    rows = [r for r, _ in results]
    for (r, a) in results:
        if r["p_pa"] == 1000.0 and (r["end"] != "closed" or r["x_mm"] == 57.0 or r["gain"]):
            tag = "plain" if r["end"] == "none" else f"x{r['x_mm']:.0f}_L{r['length_mm']:.0f}_{r['end']}_g{r['gain']}"
            instrument.write_wav(os.path.join(OUT, f"feedback_{tag}.wav"), a, FS)
    with open(os.path.join(OUT, "feedback.json"), "w") as fh:
        json.dump({"jet": rows, "passive": passive_map()}, fh, indent=1)
    return {"jet": rows, "passive": passive_map()}


# ---- write-up ---------------------------------------------------------------------------

def _fmt_regime(r):
    g = r["regime"]
    if g["kind"] == "single":
        return f"single, {g['f0']:.0f} Hz ({g['note']})"
    if g["kind"] == "multiphonic":
        return (f"**two voices**: {g['f_low']:.0f} Hz ({g['f_low_db']:.0f} dB) with {g['f_other']:.0f} Hz "
                f"({g['f_other_db']:.0f} dB)")
    return g["kind"]


def predictions_md(cups, fb):
    L = ["# Test print 1: predictions (written before printing)", "",
         "Made by `python -m synth.testprint all`. Model grades: cups S (standard lip-valve physics, "
         "never tested here), side tube S for the tube's acoustics and X for what the jet does with it.", ""]
    L += ["## Cup mouthpieces on the v3 body", "",
          "Impedance peaks seen from the lips (the notes the lips can lock to), first four, by fingering. "
          "Peak height in dB re the rim's characteristic impedance: higher means an easier slot.", ""]
    for name, r in cups.items():
        c = r["cup"]
        L.append(f"### Cup '{name}': rim {c['rim_d_mm']} mm, cup {c['cup_vol_cm3']} cm3 ({c['cup_depth_mm']} mm "
                 f"deep), throat {c['throat_d_mm']} x {c['throat_mm']} mm, backbore {c['backbore_mm']} mm; "
                 f"popping frequency {r['popping_hz']:.0f} Hz")
        L.append("")
        for mount, fing in r["fingerings"].items():
            L.append(f"On {mount}:")
            L.append("")
            L.append("| fingering | mode 1 | mode 2 | mode 3 | mode 4 |")
            L.append("|---|---|---|---|---|")
            for note, pk in fing.items():
                cells = [f"{f:.0f} Hz {note_name(f)} ({d:.0f})" for f, d in pk[:4]]
                L.append(f"| {note} | " + " | ".join(cells) + " |")
            L.append("")
        sl = "; ".join(
            (f"slot at {s['f_from']:.0f}-{s['f_to']:.0f} Hz ({note_name(s['f_to'])})" if s["kind"] == "slot" else
             f"glide {s['f_from']:.0f} to {s['f_to']:.0f} Hz ({note_name(s['f_from'])} to {note_name(s['f_to'])})")
            + f" for lips {s['lip_from']:.0f}-{s['lip_to']:.0f} Hz" for s in r["glide_slots"])
        L.append(f"Lip glide 150 to 1800 Hz at 3.5 kPa, D fingering, on section A: {sl}. "
                 f"(lips_glide_{name}.wav)")
        L.append("")
    L += ["## Section D: a closed 4 mm side tube on section A, jet at D5 fingering", "",
          "### Passive effect (grade S): the jet's first two resonances by tube length", "",
          "Standard acoustics, independent of the jet model. Depth: the first minimum of |Z_mouth + Z_bore| "
          "against the plain bore's (positive = shallower, a weaker note). Plain bore: "
          + ", ".join(f"{f:.0f} Hz" for f, _ in fb["passive"]["plain"]) + ".", "",
          "| x (mm) | tube (mm) | tube quarter-wave (Hz) | first resonance | second resonance |",
          "|---|---|---|---|---|"]
    f_plain = fb["passive"]["plain"][0][0]
    for r in fb["passive"]["rows"]:
        m = r["minima"]
        cells = [f"{f:.0f} Hz ({1200 * math.log2(f / f_plain):+.0f} c), {d:+.1f} dB" for f, d in m[:2]]
        cells += [""] * (2 - len(cells))
        L.append(f"| {r['x_mm']:.0f} | {r['length_mm']:.0f} | {r['quarter_wave_hz']:.0f} | " + " | ".join(cells) + " |")
    L += ["", "### What the jet model does with it (grade X)", "",
          "Regime and level at the mic (window and foot, coherent). 'Two voices' = strong spectral peaks off one "
          "harmonic series. The plain Straight row is the control: at 700 Pa the fitted model already sits in a "
          "high-mode window there, so two-voice results at 700 Pa are not the tube's doing.", "",
          "| x from labium (mm) | tube (mm) | end | feedback gain | 700 Pa | 1000 Pa | 1400 Pa |",
          "|---|---|---|---|---|---|---|"]
    key = {}
    for r in fb["jet"]:
        key.setdefault((r["x_mm"], r["length_mm"], r["end"], r["gain"]), {})[r["p_pa"]] = r
    order = sorted(key, key=lambda k: (k[0] is not None, k[2], k[3], k[0] or 0, k[1] or 0))
    for k in order:
        x, l, end, g = k
        byp = key[k]
        cells = [(_fmt_regime(byp[p]) + f", {byp[p]['db_spl']:.0f} dB") if p in byp else "" for p in FB_P]
        xs = "-" if x is None else f"{x:.0f}"
        ls = "-" if l is None else f"{l:.0f}"
        L.append(f"| {xs} | {ls} | {end} | {g} | " + " | ".join(cells) + " |")
    L.append("")
    return "\n".join(L)


JOINT = {"source": "3DParts/voice_sections/voice_sections.scad and reed_head/reed_head.scad (same socket)",
         "tenon_od_mm": 16.4, "socket_id_mm": 16.6, "socket_depth_mm": 14.5, "socket_chamfer_mm": 0.5,
         "tenon_len_mm": 14.0, "bore_d_mm": 13.5, "od_mm": 19.0}

SECTION_D = {
    "base": "section_A of voice_sections.scad (72 mm of bore + 14 mm tenon, socket below)",
    "port_x_from_labium_mm": 57.0,
    "port_z_from_section_bottom_mm": 41.0,
    "neck_d_mm": 4.0,
    "neck_len_mm": 2.75,
    "tube_socket_id_mm": 6.1,
    "tube_socket_depth_mm": 8.0,
    "tube_bore_mm": 4.0,
    "tube": "silicone, 4 mm ID x 6 mm OD, 300 mm, pushed into the socket; the player pinches it to set its "
            "closed length, or it is cut and plugged at the lengths below",
    "printed_tubes_mm": [90.0, 140.0, 200.0],
    "printed_tube_note": "closed at the far end, 4 mm bore, 6 mm spigot to the socket; only if no silicone tube",
    "plug": "a 6 mm x 8 mm plug flush with the socket floor, so section D plugged is section A (control)",
}


def write_design(path=os.path.join(ROOT, "design", "testprint.json")):
    spec = {"what": "Test print 1: cup mouthpieces and section D (closed side tube). Predictions in "
                    "synth/out/testprint/predictions.md, made by python -m synth.testprint all.",
            "joint": JOINT,
            "cups": {k: dict(v, popping_hz=round(popping_hz(v)), outer="socket like the head / reed_head, rim "
                             "5 mm wide with a 2.5 mm round contour, bowl-shaped cup holding cup_vol_cm3 within 10 %, "
                             "smooth throat (check with a drill bit), backbore a straight cone throat_d to 13.5 mm")
                     for k, v in CUPS.items()},
            "section_D": SECTION_D}
    with open(path, "w") as fh:
        json.dump(spec, fh, indent=1)
    return path


def main(argv=None):
    what = (argv if argv else sys.argv[1:]) or ["all"]
    os.makedirs(OUT, exist_ok=True)
    cups = cup_report() if what[0] in ("cup", "all") else json.load(open(os.path.join(OUT, "cups.json")))
    fb = feedback_report() if what[0] in ("feedback", "all") else (
        json.load(open(os.path.join(OUT, "feedback.json"))) if os.path.exists(os.path.join(OUT, "feedback.json")) else [])
    with open(os.path.join(OUT, "predictions.md"), "w", encoding="utf-8") as fh:
        fh.write(predictions_md(cups, fb))
    print("wrote", os.path.join(OUT, "predictions.md"), "and", write_design())
    return 0


if __name__ == "__main__":
    sys.exit(main())
