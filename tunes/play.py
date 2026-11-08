"""Play a score on a synth instrument: python -m tunes.play SCORE.json INSTRUMENT.json OUT.wav
    [--fit synth/instruments/jet_fit_v3_lowpass.json] [--tempo-scale 1.0]

A score is {"tempo_bpm": 70, "beat": "quarter", "notes": [["D5", 1.5], ["G5", 0.5], ...]}
on the six-hole D whistle; a note name of "-" is a rest.  Each note is rendered
on its own (tongued), with the whistle fingering for its pitch class and the
register seeded from the bore's passive resonances: first register below D6,
second from D6 up (D6 itself vents the top hole, as players do), at the fit's
blowing pressure times a register factor.  The pitch of every rendered note is
measured and listed, so a note that landed in the wrong regime is visible.
Run from D:/Source/DigitalSynth with the tmviz env on PATH.
"""
import argparse
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from synth import bore, instrument, validate  # noqa: E402

NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
# open holes, numbered from 1 at the labium end, for each pitch class on a D whistle
FINGERING = {
    "D": [], "E": [6], "F#": [6, 5], "G": [6, 5, 4], "A": [6, 5, 4, 3],
    "B": [6, 5, 4, 3, 2], "C": [1, 4, 5, 6], "C#": [1, 2, 3, 4, 5, 6],
}
D6_VENT = [1]                       # D6: top hole open, the rest closed
# blowing pressure relative to the fit's P, tried in order until the note lands:
# the model holds the first register up to about 2.3 x P, so the octave needs more
REGISTER_P = {1: [1.0, 0.8, 1.3], 2: [2.4, 3.0, 4.0, 5.0, 6.5, 8.0, 1.8]}


def midi(name):
    pc = name[:-1]
    return 12 * (int(name[-1]) + 1) + NAMES.index(pc)


def hz(name):
    return 440.0 * 2 ** ((midi(name) - 69) / 12)


def f0_of(x, fs, target, octaves=(-1, 0, 1)):
    """Pitch of the middle of a note: the candidate near target x 2^k (k in
    octaves, within 150 cents) whose first four harmonics carry the most
    spectral energy.  Reads a note that fell to the wrong register correctly,
    where autocorrelation can pick a subharmonic."""
    n = len(x)
    seg = x[n // 3: 2 * n // 3] if n > 3 * int(0.05 * fs) else x
    seg = seg - seg.mean()
    nfft = 1 << 16
    mag = np.log(np.abs(np.fft.rfft(seg * np.hanning(len(seg)), nfft)) + 1e-12)
    df = fs / nfft
    best, best_f = -np.inf, target
    for k in octaves:
        for c in np.arange(-150, 151, 4):
            f = target * 2 ** (k + c / 1200)
            s = sum(mag[int(round(m * f / df))] for m in (1, 2, 3, 4))
            if s > best:
                best, best_f = s, f
    return best_f


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("score")
    ap.add_argument("geometry")
    ap.add_argument("out")
    ap.add_argument("--fit", default=os.path.join("synth", "instruments", "jet_fit_v3_lowpass.json"))
    ap.add_argument("--tempo-scale", type=float, default=1.0, help="multiply all durations")
    ap.add_argument("--gap", type=float, default=0.03, help="silence between tongued notes, s")
    ap.add_argument("--fs", type=int, default=48000)
    args = ap.parse_args(argv)
    fs = args.fs

    with open(args.score) as fh:
        score = json.load(fh)
    with open(args.fit) as fh:
        fit = json.load(fh)
    kw = validate.jet_kwargs(fit["params"])
    P0 = fit["params"]["P"]
    beat_s = 60.0 / score["tempo_bpm"] * args.tempo_scale
    base = bore.load_geometry(args.geometry)

    instruments = {}
    pieces = []
    print(f"{os.path.basename(args.geometry)}: P {P0:.0f} Pa, jet {kw}")
    print(f"{'note':5s} {'beats':>5s} {'reg':>3s} {'target':>7s} {'got':>7s} {'cents':>6s}  {'blown':>8s}  fingering")
    for name, beats in score["notes"]:
        dur = beats * beat_s
        if name == "-":
            pieces.append(np.zeros(int(dur * fs)))
            continue
        pc = name[:-1]
        reg = 2 if midi(name) >= midi("D6") else 1
        holes = D6_VENT if name == "D6" else FINGERING[pc]
        key = tuple(holes)
        if key not in instruments:
            g = json.loads(json.dumps(base))
            g["fingering"] = {"open_holes": holes}
            instruments[key] = instrument.JetBoreInstrument(g, fs=fs, **kw)
        ins = instruments[key]
        res = ins.bore.passive_resonances(f_lo=300.0, f_hi=3000.0)
        target = hz(name)
        seed_hz = min(res, key=lambda r: abs(math.log(r / target)))     # the resonance nearest the written note
        for factor in REGISTER_P[reg]:
            env = instrument.envelope(P0 * factor, dur, fs, attack=0.012, release=0.04)
            out = ins.render(env, seed=1, seed_hz=seed_hz)
            audio = out["audio"]
            got = f0_of(audio, fs, target)
            cents = 1200 * math.log2(got / target)
            if abs(cents) < 150:
                break
        flag = "" if abs(cents) < 150 else "  <-- wrong regime"
        print(f"{name:5s} {beats:5.2f} {reg:3d} {target:7.1f} {got:7.1f} {cents:+6.0f}  {P0 * factor:5.0f} Pa  "
              f"{''.join('O' if i in holes else 'X' for i in range(1, 7))}{flag}")
        pieces.append(audio)
        pieces.append(np.zeros(int(args.gap * fs)))
    mix = np.concatenate(pieces)
    instrument.write_wav(args.out, mix, fs)
    print(f"wrote {args.out}: {len(mix) / fs:.1f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
