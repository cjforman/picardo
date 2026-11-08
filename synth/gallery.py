"""gallery.py: render one sound per catalogue mechanism, to listen to.

    python -m synth.gallery            all entries, in parallel; WAVs, manifest and index in synth/out/gallery/
    python -m synth.gallery reed lips  just those

Every WAV is normalised to -1 dBFS for listening; the manifest keeps the
true level at the microphone (dB SPL at 0.4 m from the window), so the
loudness of the mechanisms can be compared.  The pairs where loudness is the
point (strands with the jet, hiss with the jet) are mixed at physical scale
inside one file.  Grades as in notes/mechanism_catalogue.md: M measured
here, S standard physics, X speculative.  Only the jet on the v3 bore has
been compared with recordings, and its timbre predictions for modified bores
failed (notes/synth.md); everything here is a model's opinion.
"""
import json
import math
import os
import sys
from multiprocessing import Pool

import numpy as np

from . import bore, instrument, sources, branches
from .core import Compliance, Inertance, Parallel, Resistance, Series
from .jet import JetDrive

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out", "gallery")
FS = 48000
RHO, C = 1.18, 346.0
SCALE = [("D5", []), ("E5", [6]), ("F#5", [5, 6]), ("G5", [4, 5, 6]), ("A5", [3, 4, 5, 6]),
         ("B5", [2, 3, 4, 5, 6]), ("C#6", [1, 2, 3, 4, 5, 6])]


def jet_kw():
    with open(os.path.join(HERE, "instruments", "jet_fit_v3.json")) as fh:
        p = json.load(fh)["params"]
    return {"y0_m": p["y0_mm"] / 1000.0, "alpha_h": p["alpha_h"], "cp_over_u": p["cp_over_u"],
            "noise": p["noise"]}


P_JET = 1000.0      # Pa: the v3 fit's pressure; at 600-730 Pa the fitted model sits in a 4th-mode window


def geom(section="straight", holes=()):
    g = bore.recorded_geometry(section, "v3")
    g["fingering"] = {"open_holes": list(holes)}
    return g


def env(level, dur, attack=0.02, release=0.08, shape=None):
    return instrument.envelope(level, dur, FS, attack=attack, release=release, shape=shape)


def monopole(q, r=0.4):
    """Far-field pressure of a volume flow q at distance r (no delay)."""
    return RHO / (4.0 * math.pi * r) * np.gradient(np.asarray(q, float)) * FS


def through(q, transfer, r=0.48):
    """Far field of the flow transfer(f) * q (e.g. the foot of a reed body)."""
    n = len(q)
    nfft = 1 << int(math.ceil(math.log2(2 * n)))
    f = np.fft.rfftfreq(nfft, 1.0 / FS)
    fe = f.copy()
    fe[0] = 0.5 * f[1]
    pf = RHO / (4.0 * math.pi * r) * 1j * 2.0 * math.pi * f * np.fft.rfft(q, nfft) * transfer(fe)
    return np.fft.irfft(pf, nfft)[:n]


def concat(parts, gap=0.04):
    z = np.zeros(int(gap * FS))
    out = []
    for p in parts:
        out += [p, z]
    return np.concatenate(out)


def jet_note(section, holes, level, dur, junction=None, supply_from=None, gain=0.0, seed_first=True, **kw):
    """A jet note on a v3 section with a fingering.  Returns (audio, instrument, out)."""
    k = jet_kw()
    k.update(kw)
    ins = instrument.JetBoreInstrument(geom(section, holes), fs=FS, junction=junction, **k)
    f1 = None
    if seed_first:
        f1 = load_f1(ins.load) if junction else ins.bore.passive_resonances(300.0, 1500.0)[0]
    sup = None
    if supply_from is not None:
        sup = supply_from.supply(gain)
    pr = level if hasattr(level, "__len__") else env(level, dur)
    out = ins.render(pr, seed=1, seed_hz=f1, supply=sup)
    return out["audio"], ins, out


def load_f1(load, n=FS // 4):
    """First series resonance of a (linear at small amplitude) load, from its
    impulse response: what the jet should be nudged at when a branch has moved
    the bore's modes."""
    load.reset()
    p = np.zeros(n)
    for i in range(n):
        a, b = load.thevenin()
        q = 1e-9 if i == 0 else 0.0
        p[i] = a * q + b
        load.commit(q, p[i])
    load.reset()
    nf = 1 << 16
    z = np.abs(np.fft.rfft(p, nf))
    f = np.fft.rfftfreq(nf, 1.0 / FS)
    m = (f > 300.0) & (f < 1500.0)
    zm, fm = z[m], f[m]
    i = np.where((zm[1:-1] < zm[:-2]) & (zm[1:-1] <= zm[2:]))[0] + 1
    return float(fm[i[0]]) if len(i) else None


# ---- the entries --------------------------------------------------------------------------

def e_jet_sections():
    parts = [jet_note(s, [], P_JET, 1.6)[0] for s in ("straight", "stub", "bulge")]
    return concat(parts), {"title": "Jet on the v3 bore: Straight, Stub, Bulge (D5)", "grade": "M",
                           "note": "The validated source on the three measured sections, in that order. The Stub's "
                                   "missing third harmonic is the model's surest prediction; its even harmonics on "
                                   "Stub and Bulge are not trusted (they failed against the recordings)."}


def e_jet_scale():
    parts = [jet_note("straight", h, P_JET, 0.5)[0] for _, h in SCALE]
    return concat(parts, 0.02), {"title": "Jet scale on the v3 Straight", "grade": "M",
                                 "note": "D5 to C#6, the six finger holes opened from the foot. Pitch from the "
                                         "calibrated 1D model (13 cents rms on the real scale)."}


def e_jet_crescendo():
    n = int(4.0 * FS)
    pr = 150.0 * (2500.0 / 150.0) ** (np.arange(n) / n)
    pr[:960] *= np.linspace(0, 1, 960)
    return jet_note("straight", [], pr, 4.0)[0], {
        "title": "Crescendo on D5, 150 to 2500 Pa (Straight)", "grade": "M/S",
        "note": "Blowing harder brightens the note and flips the register. The model's first register spans a "
                "wider pressure range than the real head's."}


def e_twin_jet():
    g = geom("straight")
    ins = instrument.JetBoreInstrument(g, fs=FS, **jet_kw())
    fa = ins.bore.flue()
    fb = dict(fa, h=0.0008, W=0.003, y0=0.0001)
    tj = sources.TwinJet(fa, fb, RHO, FS, **jet_kw())
    n = int(3.5 * FS)
    pr = 200.0 * (2000.0 / 200.0) ** (np.arange(n) / n)
    pr[:960] *= np.linspace(0, 1, 960)
    ins.load.reset()
    out = tj.run(ins.load, pr, seed=1, seed_hz=ins.bore.passive_resonances(300, 900)[0])
    audio = instrument.radiate(out["q"], FS, ins.bore, g["mic"])["audio"]
    return audio, {"title": "Two flues on one window (cut-ups 5.5 and 3 mm), crescendo", "grade": "X",
                   "note": "Catalogue C2. The short-cut-up jet prefers higher modes than the long one; at some "
                           "pressures both regimes can be sustained at once. Mostly the stronger one wins."}


def ocarina_load(holes_open, volume_cm3=20.0):
    w_area = 0.0055 * 0.0105
    m_w = RHO * 0.003 / w_area                             # window as the neck, with end corrections
    comp = volume_cm3 * 1e-6 / (RHO * C * C)
    hole_d = [0.006, 0.007, 0.0075, 0.008]
    elems = [Compliance(comp, FS)]
    for d in hole_d[:holes_open]:
        s = math.pi * d * d / 4.0
        elems.append(Series(Inertance(RHO * (0.003 + 0.85 * d) / s, FS), Resistance(3e4)))
    return Series(Inertance(m_w, FS), Resistance(5e4), Parallel(*elems))


def e_ocarina():
    flue = {"h": 0.001, "width": 0.0105, "W": 0.0055, "windway_len": 0.026, "y0": 0.0001}
    parts = []
    for k in (0, 1, 2, 3, 4, 2, 0):
        load = ocarina_load(k)
        load.reset()
        jd = JetDrive(flue, RHO, FS, **jet_kw())
        out = jd.run(load, env(500.0, 0.45), seed=1)
        parts.append(monopole(-out["q"]))
    return concat(parts, 0.03), {"title": "Jet on a Helmholtz cavity: a 20 cm3 ocarina, holes 0 1 2 3 4 2 0", "grade": "S",
                                 "note": "Catalogue A6. Pitch set by the total open area over the volume, not by "
                                         "where the holes are. Nearly sinusoidal: no harmonic resonances above."}


def reed_note(holes, level, dur, **valve):
    cb = sources.ClosedEndBore(geom("straight", holes), mouthpiece_mm=50.0)
    v = sources.PressureValve(FS, kind="inward", **valve)
    out = v.run(cb.reflectance(FS), env(level, dur))
    return through(out["q"], cb.foot_transfer), cb


def e_reed():
    parts = [reed_note(h, 1400.0, 0.55)[0] for _, h in SCALE]
    return concat(parts, 0.03), {"title": "Single reed on the reed head + v3 body (clarinet mode), the seven D fingerings",
                                 "grade": "S", "note": "Catalogue A2. D to G speak an octave and more below the "
                                 "whistle (257 to 329 Hz) with odd harmonics only, the clarinet signature. A to C# "
                                 "squeal near the reed's own resonance: with the flute's large holes open the bore's "
                                 "peaks are too weak to hold a reed. A reed body needs smaller holes in its own "
                                 "places (sim/reed.py)."}


def e_multiphonic():
    a, cb = reed_note([3, 6], 2400.0, 2.0)
    b, _ = reed_note([2, 4, 6], 2400.0, 2.0)
    return concat([a, b]), {"title": "Reed with cross fingerings (holes 3+6, then 2+4+6 open)", "grade": "S",
                            "note": "Catalogue C5. Cross fingerings put the bore's resonances off the harmonic "
                                    "series, the recipe for a woodwind multiphonic. Here the reed locks instead: both "
                                    "fingerings give a plain harmonic series (364 and 401 Hz) with strong upper "
                                    "partials, an edgy, nasal tone rather than a beating chord. Locking is the "
                                    "commoner outcome (catalogue C1); a multiphonic needs a fingering found by search."}


def e_lips():
    from .testprint import CUPS, CupBore
    lb = CupBore(geom("straight"), CUPS["small"])
    res = [f for f, _ in lb.peaks()]
    call = [1, 2, 3, 2, 3, 4, 3, 2]
    parts = []
    for m in call:
        v = sources.PressureValve(FS, kind="sideways", f_r=sources.LIP_TUNE * res[m - 1])
        out = v.run(lb.reflectance(FS), env(3500.0, 0.32, attack=0.015))
        parts.append(through(out["q"], lb.foot_transfer))
    return concat(parts, 0.04), {"title": "The player's lips on the small cup of test print 1: a call on modes 1 to 4",
                                 "grade": "S", "note": "Catalogue A3, the most certain new source: on the small cup of "
                                 "test print 1 the body becomes a cylindrical cornett, and the lip tension picks "
                                 "the mode (1st to 4th here, D fingering). The first sits below its broad peak and "
                                 "bends with the lips; the upper ones slot."}


def e_free_reed():
    parts = []
    for prm in (sources.FREE_REED_PLA, sources.FREE_REED_BRASS):
        fr = sources.FreeReed(FS, **prm)
        q = fr.run_free(env(1800.0, 1.3))
        parts.append(monopole(q))
    return concat(parts, 0.2), {"title": "Free reed in free air: PLA tongue, then brass tongue", "grade": "X / S",
                                "note": "Catalogue A7, self-pitched: each sounds at its own tongue frequency "
                                        "(830, 890 Hz) whatever the breath. The PLA tongue needs about 1.5 kPa to "
                                        "start (its damping is a hundred times brass's); the flutter force that "
                                        "drives both is a phenomenological term."}


def tongue_length(f, prm):
    return math.sqrt(0.1615 * prm["thick"] * math.sqrt(prm["E"] / prm["rho_s"]) / f)


def e_lyrebird():
    prm = dict(sources.FREE_REED_BRASS)
    prm["length"] = tongue_length(440.0, prm)                # an A4 drone under the D-major scale
    melody = concat([jet_note("straight", h, P_JET, 0.6)[0] for _, h in SCALE[:5]], 0.02)
    reed = monopole(sources.FreeReed(FS, **prm).run_free(env(600.0, len(melody) / FS)), r=0.4)
    two_filters = melody + reed
    in_bore = []
    for _, h in SCALE[:3]:
        pr = env(P_JET, 0.6)
        port = branches.FreeReedPort(FS, pr, gate=0.5, **dict(prm, width=0.002))
        in_bore.append(jet_note("straight", h, pr, 0.6, junction={"x_split_mm": 60.0, "branch_element": port})[0])
    return concat([two_filters, concat(in_bore, 0.02)], 0.3), {
        "title": "Two voices: jet melody with a brass A4 free reed beside it (two filters), then the same reed "
                 "set into the bore wall (one filter)", "grade": "X",
        "note": "The lyrebird's lesson tried both ways. Beside the bore, radiating on its own, the self-pitched reed "
                "is a true second voice under the fingered melody. Set into the bore wall it fails twice over: its "
                "open slot is a leak that damps the bore's first mode, and when it sounds it captures the window "
                "flow, so the jet, which has no pitch of its own, follows it. Two voices in one tube need a second "
                "source that is closed when silent (a beating reed, lips), or its own filter."}


def e_aeolian():
    n = int(3.0 * FS)
    u = 15.0 + 17.0 * np.sin(np.pi * np.arange(n) / n) ** 2      # a breath swell, 15 to 32 m/s
    strands = [(0.8e-3, None), (1.2e-3, None), (1.8e-3, None)]
    total = np.zeros(n)
    for d, _ in strands:
        f_mid = 0.2 * 25.0 / d
        length = 4.730 / math.sqrt(2 * math.pi * f_mid) * (3.5e9 * (d / 2) ** 2 / 4 / 1240.0) ** 0.25
        w = sources.WakeOscillator(FS, d, length)
        p, _, _ = w.run(u)
        total += p
    jet, _, _ = jet_note("straight", [], P_JET, 3.0)
    mix = jet + total
    return concat([total / (np.max(np.abs(total)) or 1) * np.max(np.abs(jet)), mix]), {
        "title": "Aeolian strand chord (0.8, 1.2, 1.8 mm) in a breath swell; alone (normalised), then at true level "
                 "beside the jet's D5", "grade": "S tone, X lock-in",
        "note": "Catalogue A4. Each strand whistles at 0.2 U / D and slides with the breath; tuned to the shedding, "
                "they still do not lock (PLA is too heavy and damped in air). At its physical level the chord is "
                "barely audible against the whistle: about 20 dB down.",
        "levels": {"strands_db_spl": spl(total), "jet_db_spl": spl(jet)}}


def e_noise():
    jet, _, out = jet_note("straight", [], P_JET, 2.0)
    u = np.full(len(jet), 30.0)
    u[:960] *= np.linspace(0, 1, 960)
    hiss = noise_port_scaled(u)
    return concat([hiss / (np.max(np.abs(hiss)) or 1) * np.max(np.abs(jet)), jet + hiss]), {
        "title": "Noise port (1 mm slit at 30 m/s): alone (normalised), then at its estimated level with the jet",
        "grade": "S", "note": "Catalogue A8: a breath-noise colour for breathy targets.",
        "levels": {"hiss_db_spl": spl(hiss), "jet_db_spl": spl(jet)}}


def noise_port_scaled(u):
    return sources.noise_port(u, FS, slit=1e-3)


def e_dizi():
    plain = jet_note("straight", [], P_JET, 1.8)[0]
    film = branches.MembranePort(FS, f_film=1500.0, slack_um=30.0)
    a, ins, out = jet_note("straight", [], P_JET, 1.8, junction={"x_split_mm": 60.0, "branch_element": film})
    buzzed = a + monopole(np.array(film.flow))
    return concat([plain, buzzed]), {"title": "Dizi film: the Straight plain, then with a film over a 6 mm hole "
                                              "60 mm from the labium", "grade": "S kind, X model",
                                     "note": "Catalogue B8. The film is soft until it goes taut, then hard, so it "
                                             "buzzes: a few dB more upper partials here. A slacker, heavier film (a "
                                             "resonance near 400 Hz) acted as a mass-loaded hole and threw the jet "
                                             "off D5 altogether. The film's stiffness law and slack are guesses; a "
                                             "film over a printed ring is a one-evening test."}


def e_feedback():
    parts = []
    for g_fb, xi in ((0.0, None), (0.3, None), (0.3, (1.65, 1.65)), (0.3, (0.3, 3.0))):
        tube = branches.FeedbackTube(FS, length=0.12, diameter=0.004)
        j = {"x_split_mm": 100.0, "branch_element": tube, "branch_area": tube.s}
        if xi:
            j["branch_xi"], j["branch_xi_out"] = xi
        a, ins, out = jet_note("straight", [], P_JET, 1.6, junction=j, supply_from=tube, gain=g_fb)
        parts.append(a)
    return concat(parts), {"title": "Feedback tube (120 mm, 4 mm) from the bore to the windway: side branch only, "
                                    "then with 30 % of its pressure modulating the jet, then with a lossy entrance "
                                    "(1.65 both ways), then a Tesla-like one (0.3 in, 3.0 out: the same mean loss, "
                                    "rectifying)", "grade": "S model, X strength",
                           "note": "Catalogue D1 and D3. The tube acts first as a closed side branch: it moves the "
                                   "first mode from 590 to 552 Hz, and in every variant the jet then holds two "
                                   "regimes at once, a multiphonic: 552 Hz under a dominant oscillation at 3064 Hz, "
                                   "with sum and difference tones 552 Hz apart (2512, 3616, 5576, 6128 Hz). Feeding "
                                   "30 % of the tube's pressure to the jet strengthens the 552 Hz voice by about "
                                   "11 dB. The third and fourth clips separate a Tesla valve's two effects: the "
                                   "rectifying entrance sounds the same as the symmetric one of equal mean loss "
                                   "(within 0.2 dB), so the rectification adds nothing at these amplitudes. Test print 1 maps the "
                                   "branch by length: this is the zone where its quarter-wave crosses D5, and the "
                                   "fitted model also holds two regimes on the plain bore at 700 Pa, so the "
                                   "multiphonic is the jet model's guess."}


ENTRIES = {"sections": e_jet_sections, "scale": e_jet_scale, "crescendo": e_jet_crescendo, "twinjet": e_twin_jet,
           "ocarina": e_ocarina, "reed": e_reed, "multiphonic": e_multiphonic, "lips": e_lips,
           "freereed": e_free_reed, "lyrebird": e_lyrebird, "aeolian": e_aeolian, "noise": e_noise,
           "dizi": e_dizi, "feedback": e_feedback}


def spl(x):
    return float(20 * np.log10(np.sqrt(np.mean(np.square(x))) / 2e-5 + 1e-12))


def _run(name):
    audio, meta = ENTRIES[name]()
    path = os.path.join(OUT, f"{name}.wav")
    instrument.write_wav(path, audio, FS)
    meta.update({"file": f"{name}.wav", "seconds": round(len(audio) / FS, 2), "db_spl_at_mic": round(spl(audio), 1)})
    return name, meta


def main(argv=None):
    names = (argv if argv else sys.argv[1:]) or list(ENTRIES)
    os.makedirs(OUT, exist_ok=True)
    with Pool(min(len(names), os.cpu_count() or 4)) as pool:
        results = dict(pool.map(_run, names))
    man_path = os.path.join(OUT, "manifest.json")
    manifest = json.load(open(man_path)) if os.path.exists(man_path) else {}
    manifest.update(results)
    with open(man_path, "w") as fh:
        json.dump(manifest, fh, indent=1)
    lines = ["# Picardo simulator gallery", "",
             "Rendered by `python -m synth.gallery` (synth/gallery.py). Each WAV is normalised; the level column is "
             "the true level at the microphone (dB SPL at 0.4 m). Grades: M measured here, S standard physics, "
             "X speculative. Only the jet on the v3 bore has been compared with recordings.", "",
             "| file | what | grade | dB SPL |", "|---|---|---|---|"]
    for name in ENTRIES:
        if name in manifest:
            m = manifest[name]
            lines.append(f"| [{m['file']}]({m['file']}) | {m['title']} | {m['grade']} | {m['db_spl_at_mic']} |")
    lines += [""] + [f"**{manifest[n]['file']}**: {manifest[n]['note']}" + "\n" for n in ENTRIES if n in manifest]
    with open(os.path.join(OUT, "index.md"), "w") as fh:
        fh.write("\n".join(lines))
    for n, m in results.items():
        print(f"{n:12s} {m['seconds']:5.1f} s  {m['db_spl_at_mic']:6.1f} dB SPL  {m['grade']:14s} {m['title']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
