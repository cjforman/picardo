"""python -m synth render GEOMETRY.json --pressure PA [--seconds S] [--out OUT.wav]

Render the jet-on-bore instrument for a geometry JSON (see synth/bore.py) at
a steady blowing pressure, with the jet constants fitted on the Straight
recording unless --defaults, and write a WAV.  --fingering 6,5 opens holes
(numbered from 1, labium end first); --crescendo LO,HI blows an exponential
crescendo instead of a steady note.
"""
import argparse
import json
import os
import sys

import numpy as np

from . import bore, instrument, validate


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m synth", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("render")
    r.add_argument("geometry")
    r.add_argument("--pressure", type=float, default=300.0, help="blowing pressure, Pa")
    r.add_argument("--seconds", type=float, default=2.0)
    r.add_argument("--crescendo", help="LO,HI Pa, exponential over the note")
    r.add_argument("--fingering", help="open holes, e.g. 6,5")
    r.add_argument("--fs", type=int, default=48000)
    r.add_argument("--defaults", action="store_true", help="literature jet constants, not the fit")
    r.add_argument("--seed-first", action="store_true", help="nudge the jet into the first register")
    r.add_argument("--out", default="out.wav")
    args = ap.parse_args(argv)

    geom = bore.load_geometry(args.geometry)
    if args.fingering:
        geom = json.loads(json.dumps(geom))
        geom["fingering"] = {"open_holes": [int(s) for s in args.fingering.split(",")]}
    kw = {}
    if not args.defaults and os.path.exists(validate.FIT_PATH):
        with open(validate.FIT_PATH) as fh:
            kw = validate.jet_kwargs(json.load(fh)["params"])
    ins = instrument.JetBoreInstrument(geom, fs=args.fs, **kw)
    if args.crescendo:
        lo, hi = (float(s) for s in args.crescendo.split(","))
        n = int(args.seconds * args.fs)
        env = lo * (hi / lo) ** (np.arange(n) / n)
        env[:int(0.005 * args.fs)] *= np.linspace(0, 1, int(0.005 * args.fs))
    else:
        env = instrument.envelope(args.pressure, args.seconds, args.fs, attack=0.005, release=0.05)
    seed_hz = ins.bore.passive_resonances(f_lo=200.0, f_hi=2000.0)[0] if args.seed_first else None
    out = ins.render(env, seed=1, seed_hz=seed_hz)
    instrument.write_wav(args.out, out["audio"], args.fs)
    n = len(env)
    mid = out["p"][n // 2:n // 2 + int(0.1 * args.fs)]
    print(f"wrote {args.out}: {args.seconds:.1f} s at {args.fs} Hz; jet {out['u'][n // 2]:.1f} m/s and "
          f"window pressure {np.std(mid):.0f} Pa rms at mid-note; jet constants: {kw or 'literature defaults'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
