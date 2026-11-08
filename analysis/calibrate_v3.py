"""calibrate_v3.py: recalibrate the 1D model on the v3 instrument (head v3,
cut-up 5.5 mm, exit 1.0 mm; body v3, `design/recorder_v3.json`, holes drawn
1.1 mm oversize so they should play at the design diameters).

Same method as calibrate.py: grid-search the mouth correction and a residual
hole-diameter offset against the measured first-register pitches of the
Straight's scale (three takes, 2026-11-01), then check, without fitting,
head + each voice section alone (V3_HEAD_VOICES).  Writes
design/calibration_v3.json; design/calibration.json (v2) is left alone.

    python analysis/calibrate_v3.py
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "sim"))
from bore1d import Flute, cents  # noqa: E402
import voice  # noqa: E402

HERE = os.path.dirname(__file__)
design = json.load(open(os.path.join(HERE, "..", "design", "recorder_v3.json")))
sections = json.load(open(os.path.join(HERE, "..", "design", "voice_sections.json")))
holes = [(h["x_from_labium_mm"], h["d_mm"]) for h in design["holes"]]
L = design["length_labium_to_foot_mm"]
notes = design["notes"]

# first-register pitches, Hz: V3_STRAIGHT_1 take 1, take 2, V3_STRAIGHT_2
# (`python analysis/spectrum.py REC.wav --segments --step 0.1`, the scale at the start of each pass)
measured = {"D5": (594.0, 595.4, 589.3), "E5": (669.9, 678.7, 664.0), "F#5": (749.9, 753.7, 738.0),
            "G5": (795.5, 800.8, 786.0), "A5": (885.0, 889.7, 870.1), "B5": (988.9, 993.3, 973.0),
            "C#6": (1111.4, 1115.7, 1097.8)}
# head + section alone, V3_HEAD_VOICES.wav: the steady first-register notes, in playing
# order (22.7-25.8 s, 41.2-52.2 s, 58.3-62.8 s).  Which section each is was spoken, not
# written down, so they are compared with the model without assuming an order.
head_voices = [1301.0, 1283.0, 1352.0]


def predict(mouth, dd, temp):
    fl = Flute(design["bore_d_mm"], design["wall_mm"], L, [(x, d + dd) for x, d in holes], mouth, temp)
    return {n["note"]: fl.first([h - 1 for h in n["open_holes"]]) for n in notes}


def rms(mouth, dd, temp):
    p = predict(mouth, dd, temp)
    e = [cents(np.mean(f), p[n]) for n, f in measured.items()]
    return float(np.sqrt(np.mean(np.square(e)))), e


def head_voice(mouth, temp, section):
    x_j = sections["junction_from_labium_mm"]
    branch = bulge = None
    if section == "stub":
        s = sections["stub"]
        branch = (x_j, s["neck_d_mm"], s["neck_t_mm"], s["d_mm"], s["len_from_neck_axis_mm"])
    if section == "bulge":
        s = sections["bulge"]
        bulge = (x_j, s["cyl_len_mm"], s["d_mm"], s["cone_mm"])
    length = sections["head_bore_mm"] + sections["section_mm"]
    fl = voice.VoiceFlute(design["bore_d_mm"], design["wall_mm"], length, [], mouth, temp, branch=branch, bulge=bulge)
    return fl.resonances(set(), f_lo=600.0, f_hi=4000.0)[0]


def main():
    temp = design["temp_c"]
    best = None
    for mouth in np.arange(16, 40, 0.5):
        for dd in np.arange(-1.5, 1.6, 0.1):
            r, _ = rms(mouth, dd, temp)
            if best is None or r < best[0]:
                best = (r, mouth, dd)
    r, mouth, dd = best
    r0 = rms(design["mouth_corr_mm"], 0.0, temp)[0]
    r1 = min((rms(m, 0.0, temp)[0], m) for m in np.arange(16, 40, 0.5))
    print(f"v3 as designed (mouth 27 mm, holes as drawn - 1.1): rms {r0:.1f} cents")
    print(f"mouth correction alone: {r1[1]:.1f} mm, rms {r1[0]:.1f} cents")
    print(f"both: mouth {mouth:.1f} mm, residual hole offset {dd:+.1f} mm, rms {r:.1f} cents")
    p, p0 = predict(mouth, dd, temp), predict(design["mouth_corr_mm"], 0.0, temp)
    print("note   measured (3 takes)        design   fitted (cents)")
    for n in notes:
        f = measured[n["note"]]
        print(f"  {n['note']:4s} " + " ".join(f"{v:7.1f}" for v in f)
              + f"   {cents(np.mean(f), p0[n['note']]):+5.0f}   {cents(np.mean(f), p[n['note']]):+5.0f}")
    m_only = r1[1]
    print(f"head + section alone (no fit), model with the mouth-only fit {m_only:.1f} mm; "
          f"measured notes in playing order: " + ", ".join(f"{f:.0f}" for f in head_voices) + " Hz")
    hv = {"measured_in_playing_order_hz": head_voices, "model_hz": {}}
    for s in ("straight", "stub", "bulge"):
        m = head_voice(m_only, temp, s)
        hv["model_hz"][s] = m
        near = min(head_voices, key=lambda f: abs(cents(f, m)))
        print(f"  {s:8s} model {m:7.1f}; nearest measured {near:7.1f} ({cents(near, m):+5.0f} cents)")
    out = {"mouth_corr_mm": float(mouth), "hole_d_offset_mm": float(round(dd, 2)), "temp_c": temp,
           "rms_cents": r, "mouth_only_mm": float(r1[1]), "mouth_only_rms_cents": r1[0],
           "measured_hz": measured, "head_voices_check": hv,
           "source": "V3_STRAIGHT_1.MOV (2 takes), V3_STRAIGHT_2.MOV, 2026-11-01"}
    json.dump(out, open(os.path.join(HERE, "..", "design", "calibration_v3.json"), "w"), indent=1)
    print("wrote design/calibration_v3.json")


if __name__ == "__main__":
    main()
