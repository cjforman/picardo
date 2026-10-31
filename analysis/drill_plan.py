"""drill_plan.py: tune the printed body by drilling, not reprinting.

Hole positions are fixed at what was printed; the calibrated model
(design/calibration.json: mouth correction, printed-hole offset) finds the
diameter each hole needs so that each note is in tune, working from the
foot up with the holes above closed, iterated so the enlarged upper holes'
closed-hole compliance is included.  Two plans:

  A  keep the foot: tune the scale to the all-closed note as it is
     (A4 lands where the printed D5 puts it);
  B  shorten the foot so the all-closed note is D5 at A4 = 440, then drill.

Drill sizes assume the fitted offset is real shrink of the printed hole, so
a drilled hole plays at its drilled diameter.  Drill in steps and check
with a tuner: drilling only sharpens, and the model is good to about 15
cents.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "sim"))
from bore1d import Flute, cents, note_freq, bisect, MIDI, NOTE_NAMES  # noqa: E402

HERE = os.path.dirname(__file__)
design = json.load(open(os.path.join(HERE, "..", "design", "recorder_baseline.json")))
cal = json.load(open(os.path.join(HERE, "..", "design", "calibration.json")))
xs = [h["x_from_labium_mm"] for h in design["holes"]]
d_nom = [h["d_mm"] for h in design["holes"]]
dd = cal["hole_d_offset_mm"]
mouth, temp = cal["mouth_corr_mm"], cal["temp_c"]
L0 = design["length_labium_to_foot_mm"]
f_d5_measured = float(np.mean(cal["measured_hz"]["D5"]))


def flute(L, d_eff):
    return Flute(design["bore_d_mm"], design["wall_mm"], L, list(zip(xs, d_eff)), mouth, temp)


def plan(L, a4, rounds=3):
    targets = [note_freq(m, a4) for m in MIDI]
    d_eff = [d + dd for d in d_nom]                  # as printed, effective
    for _ in range(rounds):
        for k in range(1, 7):
            i = 6 - k                                   # hole to size (0 nearest the labium)
            open_set = set(range(i, 6))
            def f_of_d(d, i=i, open_set=open_set):
                de = list(d_eff)
                de[i] = d
                return flute(L, de).first(open_set)
            lo, hi = 2.5, 12.0
            d_eff[i] = bisect(f_of_d, lo, hi, targets[k], tol=0.01)
    fl = flute(L, d_eff)
    rows = []
    for k in range(7):
        open_set = set(range(6 - k, 6))
        f1 = fl.first(open_set)
        rows.append((NOTE_NAMES[k], targets[k], f1, cents(f1, targets[k])))
    return d_eff, rows


def report(title, L, a4):
    d_eff, rows = plan(L, a4)
    print(f"\n{title}: labium to foot {L:.1f} mm, A4 = {a4:.1f} Hz")
    print("hole  printed nominal  plays as  drill to   (change)")
    for i in range(6):
        print(f"  {i + 1}       {d_nom[i]:4.1f}          {d_nom[i] + dd:4.1f}      {d_eff[i]:4.1f}     {d_eff[i] - (d_nom[i] + dd):+4.1f}")
    print("note  target   model   cents")
    for n, t, f1, c in rows:
        print(f"  {n:4s} {t:7.1f} {f1:7.1f} {c:+5.0f}")
    return d_eff


if __name__ == "__main__":
    a4_as_is = 440.0 * f_d5_measured / note_freq(74)
    print(f"printed all-closed D5 measured {f_d5_measured:.1f} Hz (A4 = {a4_as_is:.1f})")
    dA = report("Plan A, keep the foot", L0, a4_as_is)
    L_440 = bisect(lambda L: flute(L, [d + dd for d in d_nom]).first(set()), 200.0, 300.0, note_freq(74), tol=0.01)
    print(f"\nfor D5 at A4 = 440 the model wants labium to foot {L_440:.1f} mm: cut {L0 - L_440:.1f} mm off the foot")
    dB = report("Plan B, foot shortened", L_440, 440.0)
    json.dump({"plan_A": {"a4": a4_as_is, "length_mm": L0, "drill_mm": dA},
               "plan_B": {"a4": 440.0, "length_mm": L_440, "cut_foot_mm": L0 - L_440, "drill_mm": dB},
               "assumes": "fitted hole offset is physical shrink; drilled holes play at drilled diameter"},
              open(os.path.join(HERE, "..", "design", "drill_plan.json"), "w"), indent=1)
    print("\nwrote design/drill_plan.json")
