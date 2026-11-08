"""bore.py: instrument geometry JSON -> the frequency-domain acoustics the
time-domain modules are built from.

The bore is `sim/voice.py`'s VoiceFlute (lossy cylinders, Keefe tone holes,
an optional closed side branch and an optional bulge, unflanged radiation at
the foot), calibrated as `design/calibration.json` says.  The head is the
mouth end correction (an inertance referred to the bore area) with its
radiation resistance, and the flue geometry the jet module needs.

Geometry JSON (lengths in mm, x measured from the labium edge toward the foot):

    {"name": "...", "temp_c": 25.0,
     "bore": {"d_mm": 13.5, "wall_mm": 2.75, "length_mm": 263.2,
              "holes": [{"x_mm": 115.9, "d_mm": 4.9}, ...],     acoustic diameters
              "branch": null | {"x_mm", "neck_d_mm", "neck_t_mm", "stub_d_mm", "stub_len_mm"},
              "bulge": null | {"x_mm", "cyl_len_mm", "d_mm", "cone_mm"}},
     "head": {"mouth_corr_mm": 27.0, "windway_h_mm": 1.1, "windway_w_mm": 10.5,
              "windway_len_mm": 26.0, "cutup_mm": 4.2, "labium_offset_mm": 0.15},
     "fingering": {"open_holes": []},                            numbered from 1
     "mic": {"r_window_m": 0.40, "r_foot_m": 0.48}}

``labium_offset_mm`` is how far the jet's centre line passes outside the
labium edge (positive: more than half the jet goes outside at rest).
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "sim"))
import bore1d  # noqa: E402
import voice  # noqa: E402

INSTRUMENT_DIR = os.path.join(HERE, "instruments")


def load_geometry(path_or_dict):
    if isinstance(path_or_dict, dict):
        return path_or_dict
    with open(path_or_dict) as fh:
        return json.load(fh)


class Bore:
    """Frequency-domain view of one geometry and fingering."""

    def __init__(self, geom):
        self.geom = geom = load_geometry(geom)
        b = geom["bore"]
        head = geom["head"]
        branch = b.get("branch")
        bulge = b.get("bulge")
        self.flute = voice.VoiceFlute(
            b["d_mm"], b["wall_mm"], b["length_mm"],
            [(h["x_mm"], h["d_mm"]) for h in b.get("holes", [])],
            head["mouth_corr_mm"], geom.get("temp_c", 25.0),
            branch=(branch["x_mm"], branch["neck_d_mm"], branch["neck_t_mm"],
                    branch["stub_d_mm"], branch["stub_len_mm"]) if branch else None,
            bulge=(bulge["x_mm"], bulge["cyl_len_mm"], bulge["d_mm"], bulge["cone_mm"]) if bulge else None)
        self.open_holes = {n - 1 for n in geom.get("fingering", {}).get("open_holes", [])}
        fl = self.flute
        self.c, self.rho, self.a = fl.c, fl.rho, fl.a
        self.area = math.pi * fl.a ** 2
        self.zc = fl.rho * fl.c / self.area
        self.mouth_corr = head["mouth_corr_mm"] / 1000.0

    # -- passive acoustics -------------------------------------------------------

    def impedance(self, f):
        """Input impedance of the bore at the labium plane (no mouth)."""
        return self.flute.bore_impedance(f, self.open_holes)

    def foot_transfer(self, f):
        """U_foot / U_labium."""
        (A, B, C, D), zl = self.flute.bore_chain(f, self.open_holes)
        return 1.0 / (C * zl + D)

    def foot_transfer_grid(self, nfft, fs):
        """foot_transfer on np.fft.rfftfreq(nfft, 1/fs), cached; computed on a
        0.5 Hz grid and interpolated."""
        key = (nfft, fs)
        cache = self.__dict__.setdefault("_foot_cache", {})
        if key not in cache:
            f = np.fft.rfftfreq(nfft, 1.0 / fs)
            fc = np.arange(0.25, f[-1] + 1.0, 0.5)
            hc = self.foot_transfer(fc)
            cache[key] = np.interp(f, fc, hc.real) + 1j * np.interp(f, fc, hc.imag)
        return cache[key]

    def mouth_inertance(self):
        """The mouth end correction as an inertance, kg/m^4."""
        return self.rho * self.mouth_corr / self.area

    def mouth_radiation_resistance(self):
        """R of a parallel R-L whose real part at low frequency is bore1d's
        mouth radiation term 0.5 (ka)^2 Zc: R = 2 Zc delta^2 / a^2."""
        return 2.0 * self.zc * self.mouth_corr ** 2 / self.a ** 2

    def mouth_impedance(self, f):
        """The parallel R-L mouth, as the time-domain model runs it."""
        w = 2.0 * math.pi * np.asarray(f, float)
        jwl = 1j * w * self.mouth_inertance()
        r = self.mouth_radiation_resistance()
        return jwl * r / (jwl + r)

    def passive_resonances(self, f_lo=200.0, f_hi=4000.0, step=0.5):
        """Minima of |Z_mouth + Z_bore| with the parallel R-L mouth."""
        f = np.arange(f_lo, f_hi, step)
        g = np.abs(self.mouth_impedance(f) + self.impedance(f))
        i = np.where((g[1:-1] < g[:-2]) & (g[1:-1] <= g[2:]))[0] + 1
        return [float(f[k]) for k in i]

    # -- the flue ----------------------------------------------------------------

    def flue(self):
        head = self.geom["head"]
        return {
            "h": head["windway_h_mm"] / 1000.0,
            "width": head["windway_w_mm"] / 1000.0,
            "W": head["cutup_mm"] / 1000.0,
            "windway_len": head.get("windway_len_mm", 26.0) / 1000.0,
            "y0": head.get("labium_offset_mm", 0.0) / 1000.0,
        }


# ---- the measured instruments -------------------------------------------------------

def recorded_geometry(section, head="v2"):
    """The instrument as recorded, for head "v2" (2026-10-30 recordings) or
    "v3" (body and head v3, printed 2026-10-31; recordings pending)."""
    if head == "v2":
        return recorded_v2_geometry(section)
    if head == "v3":
        return recorded_v3_geometry(section)
    raise ValueError(head)


def recorded_v3_geometry(section):
    """Head v3 + a voice section + body v3 (`design/recorder_v3.json`):
    labium to foot 258.6 mm, holes drawn 1.1 mm oversize so they play at the
    design's acoustic diameters, mouth correction from
    `design/calibration_v3.json` when it exists (25.5 mm, fitted on the v3
    scale; the longer window shortens it from v2's 27 mm), else 27 mm.  Head v3: windway exit 1.0 mm, cut-up 5.5 mm, labium edge
    0.4 mm above the windway floor, so 0.1 mm inside the jet's centre line.
    The voice sections are the same parts as on v2."""
    g = recorded_v2_geometry(section)
    with open(os.path.join(ROOT, "design", "recorder_v3.json")) as fh:
        v3 = json.load(fh)
    g["name"] = f"v3_{section}"
    g["note"] = "head v3 + voice section + body v3 (printed 2026-10-31); mouth correction from v2, to recalibrate"
    g["bore"]["length_mm"] = v3["length_labium_to_foot_mm"]
    g["bore"]["holes"] = [{"x_mm": h["x_from_labium_mm"], "d_mm": h["d_mm"]} for h in v3["holes"]]
    mouth = v3["mouth_corr_mm"]
    cal = os.path.join(ROOT, "design", "calibration_v3.json")
    if os.path.exists(cal):                   # the v3 scale's own calibration, mouth correction only
        with open(cal) as fh:
            mouth = json.load(fh)["mouth_only_mm"]
        g["note"] = "head v3 + voice section + body v3 (printed 2026-10-31); calibrated on the v3 scale (2026-11-01)"
    g["head"].update({"mouth_corr_mm": mouth, "windway_h_mm": 1.0, "cutup_mm": 5.5,
                      "labium_offset_mm": round(1.0 / 2 - 0.4, 3)})
    return g


def recorded_v2_geometry(section):
    """Head v2 + a voice section + the baseline body, as recorded on 2026-10-30
    (Straight, Stub, Bulge), with the calibration applied: mouth correction
    27 mm, holes 1.1 mm under the drawn diameter.  Head v2: windway exit
    1.1 mm, width 10.5 mm, cut-up 4.2 mm, labium edge 0.4 mm above the
    windway floor, so 0.15 mm inside the jet's centre line."""
    design = os.path.join(ROOT, "design")
    with open(os.path.join(design, "recorder_baseline.json")) as fh:
        base = json.load(fh)
    with open(os.path.join(design, "calibration.json")) as fh:
        cal = json.load(fh)
    with open(os.path.join(design, "voice_sections.json")) as fh:
        vs = json.load(fh)
    x_j = vs["junction_from_labium_mm"]
    branch = bulge = None
    if section == "stub":
        s = vs["stub"]
        branch = {"x_mm": x_j, "neck_d_mm": s["neck_d_mm"], "neck_t_mm": s["neck_t_mm"],
                  "stub_d_mm": s["d_mm"], "stub_len_mm": s["len_from_neck_axis_mm"]}
    elif section == "bulge":
        s = vs["bulge"]
        bulge = {"x_mm": x_j, "cyl_len_mm": s["cyl_len_mm"], "d_mm": s["d_mm"], "cone_mm": s["cone_mm"]}
    elif section != "straight":
        raise ValueError(section)
    h_exit, floor_to_labium = 1.1, 0.4
    return {
        "name": f"v2_{section}",
        "note": "head v2 + voice section + baseline body, recorded 2026-10-30; calibrated",
        "temp_c": cal["temp_c"],
        "bore": {
            "d_mm": base["bore_d_mm"], "wall_mm": base["wall_mm"],
            "length_mm": base["length_labium_to_foot_mm"],
            "holes": [{"x_mm": h["x_from_labium_mm"], "d_mm": h["d_mm"] + cal["hole_d_offset_mm"]}
                      for h in base["holes"]],
            "branch": branch, "bulge": bulge,
        },
        "head": {"mouth_corr_mm": cal["mouth_corr_mm"], "windway_h_mm": h_exit, "windway_w_mm": 10.5,
                 "windway_len_mm": 26.0, "cutup_mm": 4.2,
                 "labium_offset_mm": round(h_exit / 2 - floor_to_labium, 3)},
        "fingering": {"open_holes": []},
        "mic": {"r_window_m": 0.40, "r_foot_m": 0.48},
    }


def write_recorded_geometries():
    os.makedirs(INSTRUMENT_DIR, exist_ok=True)
    out = []
    for head, s in [(h, s) for h in ("v2", "v3") for s in ("straight", "stub", "bulge")]:
        g = recorded_geometry(s, head)
        p = os.path.join(INSTRUMENT_DIR, f"{g['name']}.json")
        with open(p, "w") as fh:
            json.dump(g, fh, indent=1)
        out.append(p)
    return out
