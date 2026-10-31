"""calibrate.py: fit the 1D model's free parameters to measured playing pitches.

The two things the model guessed are the mouth correction (the labium/window
end of the bore) and how far the printed holes are from their nominal
diameter.  Given the measured first-register pitch of each fingering on the
baseline (head + Straight + body), grid-search mouth_corr_mm and a common
hole diameter offset dd_mm to minimise the rms cents error, then predict
the short instrument (head + body, no section) as a check.

    python analysis/calibrate.py
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "sim"))
from bore1d import Flute, cents  # noqa: E402

HERE = os.path.dirname(__file__)
design = json.load(open(os.path.join(HERE, "..", "design", "recorder_baseline.json")))
holes = [(h["x_from_labium_mm"], h["d_mm"]) for h in design["holes"]]
L = design["length_labium_to_foot_mm"]
notes = design["notes"]

# measured 2026-10-30, Head_straight_holes.MOV, two takes (Hz); E5 excluded:
# both takes of E on Straight flipped to the upper register.
measured = {"D5": (580.6, 573.5), "F#5": (728.8, 724.9), "G5": (761.3, 768.4),
            "A5": (835.3, 849.8), "B5": (934.1, 950.7), "C#6": (1040.8, 1058.4)}
# the same fingerings on head + body with no section (Head_holes.MOV), in
# playing order; all closed, then one more hole open each time
short_measured = [761.5, 885.3, 1029.2, 1097.4, 1299.4, 1475.0]


def predict(mouth, dd, temp, length):
    # a shorter instrument is the same body closer to the labium: holes move with the foot
    shift = L - length
    fl = Flute(design["bore_d_mm"], design["wall_mm"], length,
               [(x - shift, d + dd) for x, d in holes], mouth, temp)
    # the design file numbers holes from 1; Flute indexes them from 0
    return {n["note"]: fl.first([h - 1 for h in n["open_holes"]]) for n in notes}


def rms(mouth, dd, temp):
    p = predict(mouth, dd, temp, L)
    e = [cents(np.mean(f), p[n]) for n, f in measured.items()]
    return float(np.sqrt(np.mean(np.square(e)))), e


def main():
    temp = design["temp_c"]
    best = None
    for mouth in np.arange(16, 46, 1.0):
        for dd in np.arange(-2.5, 1.1, 0.1):
            r, _ = rms(mouth, dd, temp)
            if best is None or r < best[0]:
                best = (r, mouth, dd)
    r, mouth, dd = best
    print(f"best fit at {temp:.0f} C: mouth_corr {mouth:.0f} mm, hole diameter offset {dd:+.1f} mm, rms {r:.0f} cents")
    # how much each parameter alone explains
    r0, _ = rms(design["mouth_corr_mm"], 0.0, temp)
    r1 = min(rms(m, 0.0, temp)[0] for m in np.arange(16, 46, 1.0))
    r2 = min(rms(design["mouth_corr_mm"], d, temp)[0] for d in np.arange(-2.5, 1.1, 0.1))
    print(f"rms cents: as designed {r0:.0f}; mouth correction alone {r1:.0f}; hole offset alone {r2:.0f}; both {r:.0f}")
    p = predict(mouth, dd, temp, L)
    p0 = predict(design["mouth_corr_mm"], 0.0, temp, L)
    print("\nbaseline (head + Straight + body): note, measured mean Hz, designed cents, fitted cents")
    for n in notes:
        name = n["note"]
        if name in measured:
            f = np.mean(measured[name])
            print(f"  {name:4s} {f:7.1f}  design {cents(f, p0[name]):+5.0f}  fit {cents(f, p[name]):+5.0f}")
        else:
            print(f"  {name:4s}   (not measured in the first register)  fit predicts {p[name]:.0f} Hz")
    # the short instrument as a check (no fitting)
    Ls = L - 72.0
    ps = predict(mouth, dd, temp, Ls)
    ps0 = predict(design["mouth_corr_mm"], 0.0, temp, Ls)
    print("\nshort instrument (head + body, 72 mm less): fingering, measured Hz, designed cents, fitted cents")
    for n, f in zip(notes, short_measured):
        print(f"  {n['note']:4s} fingering {f:7.1f}  design {cents(f, ps0[n['note']]):+5.0f}  fit {cents(f, ps[n['note']]):+5.0f}")
    json.dump({"mouth_corr_mm": float(mouth), "hole_d_offset_mm": float(dd), "temp_c": temp,
               "rms_cents": r, "measured_hz": measured, "source": "Head_straight_holes.MOV 2026-10-30"},
              open(os.path.join(HERE, "..", "design", "calibration.json"), "w"), indent=1)
    print("\nwrote design/calibration.json")


if __name__ == "__main__":
    main()
