"""validate.py: the jet-on-bore model against the recorded D5 on the Straight,
Stub and Bulge sections (brief v2, step 2, decision 4).

What is measured.  Every first-register D5 frame of each recording (the
scale's D, the long D, the start of each crescendo; 0.1 s Hann frames every
0.05 s, tonal, f0 545..600 Hz, fundamental above the second harmonic):
the median and quartiles of H2..H6 in dB re H1 over those frames.  Pooling
the frames, rather than one long note, matters: on the Straight alone the
third harmonic ranges from -14 to -34 dB between takes.  The harmonics are
picked from single frames, so where they sit in the breath noise the pick
reads the noise; the model's output is analysed by the same code, with
breath noise of its own, so that is compared like with like.

What is fitted, and the identifiability problem.  The Straight's H3..H6 sit
within a few dB of the breath-noise floor, so the Straight alone cannot pin
down how strongly the jet saturates: several (labium offset, amplification,
blowing pressure) combinations fit it about equally well and predict
different spectra on the other sections.  So the validation is an ensemble:

1. A grid over the jet's free constants and the unknown blowing pressure:
   labium offset y0, amplification alpha_i h, the vena contracta alpha_v of
   the vortex-shedding loss, breath-noise level, P, and a
   recording-chain tilt (dB/octave, the phone and room; a linear filter
   common to all three videos, applied at analysis).  c_p/U = 0.45 and
   b/h = 0.4 stay at the literature values.  (A first run with alpha_v
   fixed at 0.6 fitted the Straight only at the oscillation threshold and
   mispredicted the other sections; synth/out/run1_alpha_v_fixed/.)
2. Fit on the Straight only: the best grid point, and the ensemble of all
   points within 1.5 dB rms of it.
3. Predict Stub and Bulge with the same points: the best point's
   prediction and the ensemble's range.  No refit.
4. Register for the best point: a crescendo, and whether the twelfth
   (mode 3) can be held when the jet is nudged into it.  Measured
   (notes/voice_sections.md): Straight and Bulge overblow to the twelfth on
   a crescendo (the octave on some deliberate overblows); the Stub only
   ever to the octave.

    python -m synth.validate            grid (about 900 renders on all cores, a few minutes), figures
    python -m synth.validate --head v3 --recordings straight=A.wav,stub=B.wav,bulge=C.wav
                                        the same on the v3 instrument once it is recorded
    python -m synth.validate --head v3 --predict-only [--recordings ...]
                                        the v2-fitted model rendered on v3: a prediction made
                                        before the v3 recordings, compared with them if given

The v2 recordings are the only ones so far; the owner judges v3 (cut-up
5.5 mm, exit 1.0 mm) much better controlled, and the validation is to be
repeated on it.  Outputs carry the head in their names.
"""
import argparse
import itertools
import json
import os
import sys
from multiprocessing import Pool

import numpy as np

from . import bore, instrument, measure

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "analysis"))
from spectrum import frame_spectrum, hps_f0, read_wav  # noqa: E402

OUT_DIR = os.path.join(HERE, "out")
HEAD = "v2"                    # set by main(); which instrument the geometry and recordings are
RECORDINGS = {}                # section -> WAV path; default: the 2026-10-30 v2 videos


def fit_path(head):
    return os.path.join(HERE, "instruments", f"jet_fit_{head}.json")


FIT_PATH = fit_path("v2")
SECTIONS = ("straight", "stub", "bulge")
NAMES = {"straight": "Straight", "stub": "Stub", "bulge": "Bulge"}
FS = 48000
N_H = 6
DUR, T_AN = 0.5, 0.25
FIXED = {"cp_over_u": 0.45, "b_over_h": 0.4, "alpha_v": 0.6, "gain_model": "constant", "s_lp": 0.5}
GRIDS = {
    # v2 was played softly, near the oscillation threshold
    "v2": {"y0_mm": (0.05, 0.15, 0.25, 0.35, 0.45),
           "alpha_h": (0.15, 0.2, 0.27, 0.35, 0.45, 0.6),
           "cp_over_u": (0.35, 0.45, 0.55),
           "noise": (0.06,),
           "P": (150.0, 220.0, 320.0, 470.0, 700.0)},
    # v3 sounds far richer (H2 near H1): shifted toward stronger drive; labium drawn at 0.1 mm
    "v3": {"y0_mm": (0.0, 0.1, 0.2, 0.3, 0.4),
           "alpha_h": (0.27, 0.35, 0.45, 0.6, 0.8),
           "cp_over_u": (0.35, 0.45, 0.55),
           "noise": (0.06,),
           "P": (200.0, 300.0, 450.0, 700.0, 1000.0)},
    # v3 with a jet whose response falls at the harmonics: G = G0 / (1 + (s/s_lp)^2), s = omega b / U
    "v3_lowpass": {"y0_mm": (0.1, 0.2, 0.3, 0.4),
                   "alpha_h": (0.35, 0.45, 0.6, 0.8),
                   "cp_over_u": (0.35, 0.45),
                   "gain_model": ("lowpass",),
                   "s_lp": (0.15, 0.3, 0.6),
                   "noise": (0.06,),
                   "P": (300.0, 450.0, 700.0, 1000.0)},
}
GRID = GRIDS["v2"]
REGISTER_MEASURED = {
    "v2": ((1745, "measured crescendo, Straight and Bulge: the twelfth (1725-1770 Hz)"),
           (1150, "measured overblow, all three sometimes; Stub always: the octave (1145-1165 Hz)")),
    "v3": ((1770, "measured, Straight and Bulge: octave and twelfth (1763-1813 Hz) both reached"),
           (1170, "measured, all three: the octave (1149-1194 Hz); Stub never the twelfth, but D7 (2380-2430 Hz)")),
}
TILTS = (0.0, -3.0, -6.0)
ACCEPT_DB = 1.5


# ---- frame analysis, identical for recordings and renders -----------------------------

def frame_stats(xw, xf, sr, step=0.05, win=0.1, t0=0.0, t1=None, tilt_db_oct=0.0):
    """Per frame: time, level (dB of the frame's spectral power), f0,
    harmonics 1..N_H (dB re H1), and tonality (peak 25 dB over the median
    spectrum).  ``xf`` (optional) is added in power.  ``tilt_db_oct`` filters
    by that many dB per octave (re 1 kHz) first."""
    t1 = t1 if t1 is not None else len(xw) / sr - win
    rows = []
    for t in np.arange(t0, t1, step):
        fr, sw = frame_spectrum(xw, sr, t, win)
        if fr is None:
            break
        pw = sw ** 2
        if xf is not None:
            pw = pw + frame_spectrum(xf, sr, t, win)[1] ** 2
        if tilt_db_oct:
            pw = pw * (np.maximum(fr, 20.0) / 1000.0) ** (tilt_db_oct / 3.0103)
        sp = np.sqrt(pw)
        f0 = hps_f0(fr, sp, f_lo=300.0)
        df = fr[1] - fr[0]
        if not np.isfinite(f0) or f0 <= 0 or int(N_H * f0 * 1.04 / df) + 1 >= len(sp):
            continue
        h = np.array([20 * np.log10(sp[int(k * f0 * 0.96 / df):int(k * f0 * 1.04 / df) + 1].max() + 1e-15)
                      for k in range(1, N_H + 1)])
        med = 20 * np.log10(np.median(sp[int(150 / df):]) + 1e-15)
        gap = 20 * np.log10(np.median(sp[int(1.25 * f0 / df):int(1.75 * f0 / df)]) + 1e-15)
        rows.append((t, 10 * np.log10(np.sum(pw) + 1e-30), f0, h - h[0], h[0] - med > 25.0, h[0] - gap > 15.0))
    return rows


def first_register(rows, f_lo, f_hi):
    """Tonal frames with f0 in range whose fundamental stands 15 dB clear of
    the spectrum between it and the second harmonic.  A frame flipped to the
    octave can still read an f0 near D5, but then has only noise there.  (An
    earlier version required H1 > H2, which drops genuine first-register
    frames of v3, where H2 often equals or beats H1.)"""
    return [(t, lev, f0, h) for t, lev, f0, h, ton, clear in rows if ton and clear and f_lo < f0 < f_hi]


def measured(section):
    paths = RECORDINGS.get(section) or os.path.join(measure.RECORDINGS, measure.LONG_D[section][0])
    if HEAD == "v2":
        f_lo, f_hi = 545.0, 600.0
    else:                                   # around the model D5, allowing a soft, flat note
        f1 = bore.Bore(bore.recorded_geometry(section, HEAD)).passive_resonances(300.0, 900.0)[0]
        f_lo, f_hi = 0.93 * f1, 1.04 * f1
    rows = []
    for path in paths.split("+"):             # several videos of one section pool their frames
        x, sr = read_wav(path)
        rows += first_register(frame_stats(x, None, sr), f_lo, f_hi)
    h = np.array([r[3] for r in rows])
    return {"n": len(rows), "harms": h, "f0": float(np.median([r[2] for r in rows])),
            "med": np.median(h, axis=0), "q1": np.percentile(h, 25, axis=0), "q3": np.percentile(h, 75, axis=0)}


# ---- the model ----------------------------------------------------------------------

def jet_kwargs(params):
    kw = {"y0_m": params["y0_mm"] / 1000.0, "alpha_h": params["alpha_h"], "noise": params["noise"]}
    if params.get("gain_model", "constant") == "constant":
        kw["s_lp"] = FIXED["s_lp"]
    for k in FIXED:
        kw[k] = params.get(k, FIXED[k])
    return kw


def render_note(section, params, pressure=None, dur=DUR, seed_mode=1):
    g = bore.recorded_geometry(section, HEAD)
    ins = instrument.JetBoreInstrument(g, fs=FS, **jet_kwargs(params))
    res = ins.bore.passive_resonances(f_lo=300.0, f_hi=2500.0)
    P = params["P"] if pressure is None else pressure
    out = ins.render(instrument.envelope(P, dur, FS, attack=0.005), seed=1, seed_hz=res[seed_mode - 1])
    out["f_passive"] = res
    return out


def note_stats(out, tilts=TILTS, dur=DUR):
    """{tilt: median H1..H6 over the frames of the last T_AN s} and whether
    the note is on the first register."""
    f1 = out["f_passive"][0]
    res = {}
    on = True
    for tilt in tilts:
        rows = frame_stats(out["window"], out["foot"], FS, step=0.025, t0=dur - T_AN, t1=dur - 0.1, tilt_db_oct=tilt)
        f0 = np.median([r[2] for r in rows])
        on = on and abs(f0 / f1 - 1.0) < 0.05
        res[tilt] = np.median(np.array([r[3] for r in rows]), axis=0)
    return res, on


def _grid_worker(job):
    global HEAD
    section, params, HEAD = job              # worker processes start with the default head
    res, on = note_stats(render_note(section, params))
    return section, params, {t: v.tolist() for t, v in res.items()}, on


def run_grid(processes=None, log=print):
    names = list(GRID)
    points = [dict(zip(names, v)) for v in itertools.product(*GRID.values())]
    jobs = [(s, p, HEAD) for p in points for s in SECTIONS]
    log(f"grid: {len(points)} points x {len(SECTIONS)} sections = {len(jobs)} renders", flush=True)
    with Pool(processes) as pool:
        results = pool.map(_grid_worker, jobs, chunksize=4)
    table = {}
    for s, p, res, on in results:
        key = tuple(p[n] for n in names)
        table.setdefault(key, {})[s] = {"h": {float(t): np.array(v) for t, v in res.items()}, "on": on}
    return names, table


def ensemble(names, table, meas):
    """Score every (grid point, tilt) on the Straight; return all rows sorted."""
    rows = []
    for key, secs in table.items():
        if not all(secs[s]["on"] for s in SECTIONS):
            continue
        for tilt in TILTS:
            e = secs["straight"]["h"][tilt][1:] - meas["straight"]["med"][1:]
            rms = float(np.sqrt(np.mean(e ** 2)))
            p = dict(zip(names, key))
            p["tilt_db_oct"] = tilt
            rows.append((rms, p, {s: secs[s]["h"][tilt] for s in SECTIONS}))
    rows.sort(key=lambda r: r[0])
    return rows


# ---- register ------------------------------------------------------------------------

def regimes_of(out, P):
    f1 = out["f_passive"][0]
    track = []
    for t in np.arange(0.05, len(out["audio"]) / FS - 0.1, 0.025):
        fr, sp = frame_spectrum(out["audio"], FS, t, 0.05)
        track.append((float(t), float(P[int(t * FS)]), float(hps_f0(fr, sp, f_lo=300.0))))
    runs = []
    for t, p, f0 in track:
        m = int(round(f0 / f1))
        if runs and runs[-1][0] == m:
            runs[-1][4] = t
        else:
            runs.append([m, p, f0, t, t])
    regimes = []
    for m, p, f0, ts, te in runs:
        if te - ts >= 0.1 and (not regimes or regimes[-1]["mode"] != m):
            regimes.append({"mode": m, "from_pa": float(p), "f0": float(f0)})
    return regimes, track


def register(section, params):
    g = bore.recorded_geometry(section, HEAD)
    ins = instrument.JetBoreInstrument(g, fs=FS, **jet_kwargs(params))
    res = ins.bore.passive_resonances(f_lo=300.0, f_hi=2500.0)
    dur = 4.0
    n = int(dur * FS)
    P = 80.0 * (2500.0 / 80.0) ** (np.arange(n) / n)
    na = int(0.005 * FS)
    P[:na] *= 0.5 * (1 - np.cos(np.pi * np.arange(na) / na))
    out = ins.render(P, seed=1, seed_hz=res[0])
    out["f_passive"] = res
    regimes, track = regimes_of(out, P)
    hold3 = {}
    for p3 in (1000.0, 1500.0, 2200.0, 3000.0):
        o = render_note(section, params, pressure=p3, dur=0.4, seed_mode=3)
        fr, sp = frame_spectrum(o["audio"], FS, 0.3, 0.1)
        hold3[p3] = round(float(hps_f0(fr, sp, f_lo=300.0)) / res[0], 2)
    return {"regimes": regimes, "track": track, "mode3_seeded": hold3, "audio": out["audio"]}


# ---- figures --------------------------------------------------------------------------

def figure_harmonics(meas, best, ens, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    rms0, p0, h0 = best
    fig, axes = plt.subplots(1, 3, figsize=(15, 5), sharey=True)
    k = np.arange(1, N_H + 1)
    lo = {s: np.min([h[s] for _, _, h in ens], axis=0) for s in SECTIONS}
    hi = {s: np.max([h[s] for _, _, h in ens], axis=0) for s in SECTIONS}
    for ax, s in zip(axes, SECTIONS):
        m = meas[s]
        jit = (np.random.default_rng(0).random(m["harms"].shape) - 0.5) * 0.3
        ax.plot((k + jit)[:, :], m["harms"], ".", ms=1.5, color="#9db7d5", alpha=0.35, zorder=1)
        ax.errorbar(k - 0.06, m["med"], yerr=[m["med"] - m["q1"], m["q3"] - m["med"]], fmt="o-", color="#1f4e8c",
                    lw=1.8, capsize=3, zorder=4, label=f"measured: median, quartiles ({m['n']} frames)")
        ax.fill_between(k, lo[s], hi[s], color="#e8a87c", alpha=0.4, lw=0, zorder=2,
                        label=f"model ensemble: {len(ens)} fits within {ACCEPT_DB} dB of the best on Straight")
        ax.plot(k + 0.06, h0[s], "s-", color="#b5541c", lw=1.8, zorder=5,
                label="model, best fit on Straight" if s == "straight" else "model, predicted from the Straight fit")
        d = h0[s][1:5] - m["med"][1:5]
        ax.set_title(f"{NAMES[s]}" + (" (fitted)" if s == "straight" else " (predicted)")
                     + f": H2..H5 model - measured " + " ".join(f"{v:+.0f}" for v in d) + " dB",
                     fontsize=10, loc="left")
        ax.set_xticks(k)
        ax.set_xlabel("harmonic of D5")
        ax.set_ylim(-55, 3)
        ax.grid(alpha=0.3)
        if s == "straight":
            ax.set_ylabel("dB re fundamental")
            ax.legend(fontsize=7.5, loc="lower left")
    fig.suptitle(f"D5, head {HEAD} + voice section + body: recordings (blue) and jet-drive model (orange).  Best fit: "
                 f"y0 {p0['y0_mm']:.2f} mm, alpha_i h {p0['alpha_h']:.2f}, noise {p0['noise']:.2f} b, "
                 f"c_p/U {p0.get('cp_over_u', 0.45):.2f}, P {p0['P']:.0f} Pa, chain {p0['tilt_db_oct']:+.0f} dB/oct "
                 f"(Straight rms {rms0:.1f} dB)", fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=115)
    return path


def figure_register(reg, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    colors = {"straight": "#1f4e8c", "stub": "#b5541c", "bulge": "#3c8c3c"}
    for s in SECTIONS:
        tr = np.array(reg[s]["track"])
        ax.semilogx(tr[:, 1], tr[:, 2], ".", ms=2.5, color=colors[s], label=f"{NAMES[s]}, model crescendo")
    for f, lab in REGISTER_MEASURED[HEAD]:
        ax.axhline(f, color="0.4", ls="--", lw=0.8)
        ax.text(82, f * 1.03, lab, fontsize=7, color="0.3")
    ax.set_xlabel("blowing pressure, Pa")
    ax.set_ylabel("sounding frequency, Hz")
    ax.set_ylim(300, 3000)
    ax.grid(alpha=0.3, which="both")
    ax.legend(fontsize=8, loc="upper left", markerscale=4)
    ax.set_title("Register change on D5: model crescendo 80 to 2500 Pa (best fit)", loc="left")
    fig.tight_layout()
    fig.savefig(path, dpi=115)
    return path


def predict_only(fit_file, have_recordings):
    """Render the fitted model on HEAD's geometry at the fitted pressure (band
    x0.7..1.4) and compare with recordings when there are any."""
    with open(fit_file) as fh:
        params = json.load(fh)["params"]
    tilt = params.get("tilt_db_oct", 0.0)
    pred, band = {}, {}
    for s in SECTIONS:
        pred[s] = note_stats(render_note(s, params), tilts=(tilt,))[0][tilt]
        band[s] = [note_stats(render_note(s, params, pressure=params["P"] * f), tilts=(tilt,))[0][tilt]
                   for f in (0.7, 1.4)]
        print(f"{HEAD} {s:8s} predicted H2..H6 " + " ".join(f"{v:6.1f}" for v in pred[s][1:])
              + "   P x0.7..1.4: " + " ".join(f"{min(a, b):.0f}..{max(a, b):.0f}"
                                            for a, b in zip(band[s][0][1:], band[s][1][1:])))
    meas = {s: measured(s) for s in SECTIONS} if have_recordings else None
    summary = {"head": HEAD, "params": params, "fit_file": fit_file, "sections": {}}
    for s in SECTIONS:
        row = {"predicted": pred[s].tolist(), "band": [b.tolist() for b in band[s]]}
        if meas:
            row.update({"measured_med": meas[s]["med"].tolist(), "diff": (pred[s] - meas[s]["med"]).tolist()})
            print(f"{s:8s} measured " + " ".join(f"{v:6.1f}" for v in meas[s]["med"][1:])
                  + "  diff " + " ".join(f"{v:+6.1f}" for v in (pred[s] - meas[s]["med"])[1:]))
        summary["sections"][s] = row
        instrument.write_wav(os.path.join(OUT_DIR, f"model_{HEAD}_{s}_D5.wav"),
                             render_note(s, params, dur=2.0)["audio"], FS)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.6), sharey=True)
    k = np.arange(1, N_H + 1)
    for ax, s in zip(axes, SECTIONS):
        ax.fill_between(k, np.minimum(*band[s]), np.maximum(*band[s]), color="#e8a87c", alpha=0.4, lw=0,
                        label="model, P x 0.7 .. 1.4")
        ax.plot(k, pred[s], "s-", color="#b5541c", lw=1.8, label=f"model fitted on v2, rendered on {HEAD}")
        if meas:
            m = meas[s]
            ax.errorbar(k - 0.06, m["med"], yerr=[m["med"] - m["q1"], m["q3"] - m["med"]], fmt="o-",
                        color="#1f4e8c", lw=1.8, capsize=3, label=f"measured {HEAD} ({m['n']} frames)")
        ax.set_title(f"{NAMES[s]}, D5 on {HEAD}", loc="left")
        ax.set_xticks(k)
        ax.set_xlabel("harmonic")
        ax.set_ylim(-55, 3)
        ax.grid(alpha=0.3)
        if s == "straight":
            ax.set_ylabel("dB re fundamental")
            ax.legend(fontsize=8, loc="lower left")
    fig.suptitle(f"Prediction for the {HEAD} instrument from the jet constants fitted on the v2 Straight", fontsize=11)
    fig.tight_layout()
    path = os.path.join(OUT_DIR, f"prediction_D5_{HEAD}.png")
    fig.savefig(path, dpi=115)
    print("wrote", path)
    with open(os.path.join(OUT_DIR, f"prediction_D5_{HEAD}.json"), "w") as fh:
        json.dump(summary, fh, indent=1)
    return 0


def main(argv=None):
    global HEAD, FIT_PATH, GRID
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--processes", type=int, default=None)
    ap.add_argument("--head", choices=("v2", "v3"), default="v2")
    ap.add_argument("--recordings", help="straight=PATH[+PATH],stub=PATH,bulge=PATH (default: the v2 videos)")
    ap.add_argument("--predict-only", action="store_true", help="render the saved fit on this head; no grid")
    ap.add_argument("--fit", default=fit_path("v2"), help="fit file for --predict-only")
    ap.add_argument("--grid", help="a GRIDS entry (default: the head's own); outputs carry its name")
    args = ap.parse_args(argv)
    HEAD = args.head
    tag = args.grid or HEAD
    FIT_PATH = fit_path(tag)
    GRID = GRIDS[tag]
    if args.recordings:
        RECORDINGS.update(dict(kv.split("=", 1) for kv in args.recordings.split(",")))
    elif HEAD != "v2" and not args.predict_only:
        ap.error("--head v3 needs --recordings (or --predict-only)")
    os.makedirs(OUT_DIR, exist_ok=True)
    if args.predict_only:
        return predict_only(args.fit, bool(args.recordings) or HEAD == "v2")
    meas = {s: measured(s) for s in SECTIONS}
    for s in SECTIONS:
        m = meas[s]
        print(f"measured {s:8s} {m['n']:3d} frames, f0 {m['f0']:.1f}  H2..H6 median "
              + " ".join(f"{v:6.1f}" for v in m["med"][1:]) + "  IQR "
              + " ".join(f"{a:.0f}..{b:.0f}" for a, b in zip(m["q1"][1:], m["q3"][1:])), flush=True)
    names, table = run_grid(args.processes)
    rows = ensemble(names, table, meas)
    best = rows[0]
    ens = [r for r in rows if r[0] <= best[0] + ACCEPT_DB]
    print(f"best fit on Straight: rms {best[0]:.2f} dB at {best[1]}; ensemble {len(ens)} of {len(rows)}")
    summary = {"best": {"rms_db": best[0], "params": best[1]}, "ensemble_size": len(ens), "sections": {}}
    for s in SECTIONS:
        d = best[2][s] - meas[s]["med"]
        lo = np.min([h[s] for _, _, h in ens], axis=0)
        hi = np.max([h[s] for _, _, h in ens], axis=0)
        inside = (meas[s]["med"] >= lo - 1e-9) & (meas[s]["med"] <= hi + 1e-9)
        print(f"{s:8s} best  " + " ".join(f"{v:6.1f}" for v in best[2][s][1:]))
        print(f"         meas  " + " ".join(f"{v:6.1f}" for v in meas[s]["med"][1:]))
        print(f"         diff  " + " ".join(f"{v:+6.1f}" for v in d[1:]))
        print(f"         ens   " + " ".join(f"{a:.0f}..{b:.0f}" for a, b in zip(lo[1:], hi[1:]))
              + "   measured inside: " + " ".join("y" if v else "n" for v in inside[1:]))
        summary["sections"][s] = {"measured_med": meas[s]["med"].tolist(), "measured_q1": meas[s]["q1"].tolist(),
                                  "measured_q3": meas[s]["q3"].tolist(), "measured_n": meas[s]["n"],
                                  "best": best[2][s].tolist(), "diff": d.tolist(),
                                  "ens_lo": lo.tolist(), "ens_hi": hi.tolist(), "inside": inside.tolist()}
    # the ensemble member that does best on all three, for the record (not a fit)
    allbest = min(ens, key=lambda r: np.sqrt(np.mean([(r[2][s][1:5] - meas[s]["med"][1:5]) ** 2 for s in SECTIONS])))
    summary["ensemble_member_best_on_all"] = {
        "params": allbest[1], "straight_rms": allbest[0],
        "diff": {s: (allbest[2][s] - meas[s]["med"]).tolist() for s in SECTIONS}}
    print("ensemble member closest on all three (not a fit, a check of reach):", allbest[1])
    for s in SECTIONS:
        print(f"   {s:8s} diff " + " ".join(f"{v:+6.1f}" for v in (allbest[2][s] - meas[s]["med"])[1:]))
    print("wrote", figure_harmonics(meas, best, ens, os.path.join(OUT_DIR, f"validation_D5_{tag}.png")), flush=True)
    reg = {}
    for s in SECTIONS:
        reg[s] = register(s, best[1])
        print(f"{s}: crescendo " + " -> ".join(f"mode {r['mode']} from {r['from_pa']:.0f} Pa ({r['f0']:.0f} Hz)"
                                               for r in reg[s]["regimes"])
              + f"; twelfth nudged, f/f1 at P: {reg[s]['mode3_seeded']}", flush=True)
        summary["sections"][s]["register"] = {"regimes": reg[s]["regimes"],
                                              "mode3_seeded": {str(k): v for k, v in reg[s]["mode3_seeded"].items()}}
        instrument.write_wav(os.path.join(OUT_DIR, f"model_{tag}_{s}_D5_crescendo.wav"), reg[s]["audio"], FS)
        instrument.write_wav(os.path.join(OUT_DIR, f"model_{tag}_{s}_D5.wav"),
                             render_note(s, best[1], dur=2.0)["audio"], FS)
    print("wrote", figure_register(reg, os.path.join(OUT_DIR, f"validation_register_{tag}.png")))
    with open(FIT_PATH, "w") as fh:
        json.dump({"params": best[1], "rms_db": best[0], "fs": FS, "fixed": FIXED,
                   "head": HEAD, "recordings": RECORDINGS or "2026-10-30 v2 videos",
                   "target": "median H2..H6 of all first-register D5 frames of the Straight recording"},
                  fh, indent=1)
    with open(os.path.join(OUT_DIR, f"validation_D5_{tag}.json"), "w") as fh:
        json.dump(summary, fh, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
