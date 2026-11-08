"""Physics checks for the catalogue modules (brief v2, step 3: frequency against
the standard physics for each).

    pytest synth/test_modules.py      (printagent env)
    python synth/test_modules.py
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from synth import bore, branches, gallery, instrument, sources  # noqa: E402
from synth.test_synth import f0_of, plain_pipe  # noqa: E402

FS = 48000
RHO, C = 1.18, 346.0


def z_min(element, f_lo, f_hi, n_f=41, dur=0.12):
    """Frequency of the minimum of |p / Q| of a one-port, measured by driving it
    with a sinusoidal flow at n_f frequencies and locking in on the pressure
    over the last third of each run (an impulse is unsuitable: a trapezoidal
    inertance rings at Nyquist, a spring holds a step)."""
    freqs = np.linspace(f_lo, f_hi, n_f)
    zs = []
    n = int(dur * FS)
    t = np.arange(n) / FS
    for f in freqs:
        element.reset()
        q = 1e-7 * np.sin(2 * math.pi * f * t) * np.minimum(1.0, t / 0.01)
        p = np.zeros(n)
        for i in range(n):
            a, b = element.thevenin()
            p[i] = a * q[i] + b
            element.commit(q[i], p[i])
        k = slice(2 * n // 3, n)
        c, s_ = np.mean(p[k] * np.cos(2 * math.pi * f * t[k])), np.mean(p[k] * np.sin(2 * math.pi * f * t[k]))
        zs.append(2.0 * math.hypot(c, s_) / 1e-7)
    i = int(np.argmin(zs))
    if 0 < i < len(zs) - 1:                         # parabolic refinement
        y0, y1, y2 = zs[i - 1], zs[i], zs[i + 1]
        d = y0 - 2 * y1 + y2
        return float(freqs[i] + (0.5 * (y0 - y2) / d if d else 0.0) * (freqs[1] - freqs[0]))
    return float(freqs[i])


def test_reed_plays_below_the_first_impedance_maximum_with_odd_harmonics():
    # the reed head on the v3 body, holes closed (on a bare pipe this reed prefers the second mode)
    cb = sources.ClosedEndBore(bore.recorded_geometry("straight", "v3"), mouthpiece_mm=50.0)
    zmax = cb.resonances()[0]
    out = sources.PressureValve(FS, kind="inward").run(cb.reflectance(FS), instrument.envelope(1400.0, 0.5, FS))
    f0, h = f0_of(out["p"], FS, 0.3, 0.5, f_lo=100.0)
    assert 0.85 * zmax < f0 < 1.0 * zmax            # a reed's compliance flattens it a little
    assert h[1] < h[2] - 10.0                       # closed-open: odd harmonics dominate


def test_lips_lock_to_the_bore_resonance_they_are_set_near():
    from synth import testprint
    lb = testprint.CupBore(gallery.geom("straight"), testprint.CUPS["small"])
    res = [f for f, _ in lb.peaks()]
    for mode in (2, 3):
        out = sources.PressureValve(FS, kind="sideways", f_r=sources.LIP_TUNE * res[mode - 1]).run(
            lb.reflectance(FS), instrument.envelope(3000.0, 0.5, FS))
        f0, _ = f0_of(out["p"], FS, 0.3, 0.5)
        assert abs(f0 / res[mode - 1] - 1.0) < 0.05


def test_free_reed_is_self_pitched():
    fr = sources.FreeReed(FS, **sources.FREE_REED_BRASS)
    for P in (600.0, 1500.0):
        q = sources.FreeReed(FS, **sources.FREE_REED_BRASS).run_free(instrument.envelope(P, 0.6, FS))
        f0, _ = f0_of(q, FS, 0.4, 0.6)
        assert abs(f0 / fr.f1 - 1.0) < 0.015       # its own frequency, whatever the breath


def test_aeolian_tone_at_strouhal():
    w = sources.WakeOscillator(FS, 2e-3, 16e-3)
    p, fsh, _ = w.run(np.full(FS // 2, 25.0))
    f0, _ = f0_of(p, FS, 0.3, 0.5)
    assert abs(f0 / (0.2 * 25.0 / 2e-3) - 1.0) < 0.03


def test_helmholtz_network_rings_at_its_formula():
    load = gallery.ocarina_load(0)
    m = RHO * 0.003 / (0.0055 * 0.0105)
    comp = 20e-6 / (RHO * C * C)
    f_h = 1.0 / (2.0 * math.pi * math.sqrt(m * comp))
    assert abs(z_min(load, 1200.0, 2300.0) / f_h - 1.0) < 0.02


def test_film_port_is_a_resonant_branch_at_small_amplitude():
    film = branches.MembranePort(FS, f_film=500.0, taut_ratio=0.0)
    assert abs(z_min(film, 300.0, 750.0) / 500.0 - 1.0) < 0.03


def test_feedback_tube_is_a_closed_quarter_wave_branch():
    tube = branches.FeedbackTube(FS, length=0.12, diameter=0.004, loss=0.97)
    assert abs(z_min(tube, 550.0, 900.0) / (C / (4 * 0.12)) - 1.0) < 0.03


if __name__ == "__main__":
    failed = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("ok  ", name)
            except AssertionError as e:
                failed += 1
                print("FAIL", name, e)
    sys.exit(1 if failed else 0)
