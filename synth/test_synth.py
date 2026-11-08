"""Checks for the synth: the time-domain modules reproduce the frequency-domain
acoustics on a plain pipe, the lumped elements ring where they should, the
fused jet kernel is the generic one, and the jet on a plain pipe behaves like
a flue pipe (first register near the passive resonance at a recorder's
Strouhal number, octave when overblown, converged in the sample rate).

    pytest synth            (printagent env has pytest)
    python synth/test_synth.py
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from synth import bore, instrument  # noqa: E402
from synth.core import Compliance, Inertance, Parallel, Resistance, Series  # noqa: E402

FS = 48000
CENT = 1200.0 / math.log(2.0)


def plain_pipe(length_mm=263.2, d_mm=13.5):
    return {"name": "plain", "temp_c": 25.0,
            "bore": {"d_mm": d_mm, "wall_mm": 2.75, "length_mm": length_mm, "holes": [],
                     "branch": None, "bulge": None},
            "head": {"mouth_corr_mm": 27.0, "windway_h_mm": 1.1, "windway_w_mm": 10.5,
                     "windway_len_mm": 26.0, "cutup_mm": 4.2, "labium_offset_mm": 0.15},
            "fingering": {"open_holes": []}, "mic": {"r_window_m": 0.4, "r_foot_m": 0.48}}


def minima(f, g):
    i = np.where((g[1:-1] < g[:-2]) & (g[1:-1] <= g[2:]))[0] + 1
    return f[i]


def f0_of(x, fs, t0, t1, f_lo=300.0):
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "analysis"))
    from spectrum import average_spectrum, harmonics_db, hps_f0
    fr, db = average_spectrum(x, fs, t0, t1)
    lin = 10 ** (db / 20)
    f0 = hps_f0(fr, lin, f_lo=f_lo)
    return f0, harmonics_db(fr, lin, f0, n=4)[0]


def test_reflection_function_keeps_the_resonances():
    ins = instrument.JetBoreInstrument(plain_pipe(), fs=FS)
    bo = ins.bore
    assert ins.refl.noncausal < 1e-6
    f = np.arange(300.0, 2600.0, 0.5)
    zm = bo.mouth_impedance(f)
    ref = minima(f, np.abs(zm + bo.impedance(f)))[:4]
    got = minima(f, np.abs(zm + ins.refl.impedance_check(f)))[:4]
    assert len(ref) == len(got) == 4
    assert np.all(np.abs(CENT * np.log(got / ref)) < 2.0)


def test_time_domain_load_matches_passive_resonances():
    """Drive the mouth + bore network with a flow impulse; its p/Q spectrum has
    its minima where the frequency-domain model says."""
    ins = instrument.JetBoreInstrument(plain_pipe(), fs=FS)
    load = ins.load
    load.reset()
    n = FS // 2
    p = np.zeros(n)
    for i in range(n):
        a, b = load.thevenin()
        q = 1e-6 if i == 0 else 0.0
        p[i] = a * q + b
        load.commit(q, p[i])
    z = np.fft.rfft(p) / 1e-6
    f = np.fft.rfftfreq(n, 1.0 / FS)
    m = (f > 300) & (f < 2600)
    got = minima(f[m], np.abs(z[m]))[:4]
    ref = np.array(ins.bore.passive_resonances(300.0, 2600.0, 0.5)[:4])
    assert np.all(np.abs(CENT * np.log(got / ref)) < 4.0)      # 2 Hz bins
    # and the open-open pipe with end corrections, to a percent
    bo = ins.bore
    ideal = bo.c / (2.0 * (bo.flute.length + bo.mouth_corr + 0.6133 * bo.a))
    assert abs(ref[0] / ideal - 1.0) < 0.01


def _load_resonances(load, n=FS // 2):
    load.reset()
    p = np.zeros(n)
    for i in range(n):
        a, b = load.thevenin()
        q = 1e-6 if i == 0 else 0.0
        p[i] = a * q + b
        load.commit(q, p[i])
    z = np.fft.rfft(p) / 1e-6
    f = np.fft.rfftfreq(n, 1.0 / FS)
    m = (f > 300) & (f < 2600)
    return minima(f[m], np.abs(z[m]))[:4]


def test_split_bore_without_loss_is_the_bore():
    """Cutting the bore at the section (waveguide + node + the rest, and the
    Stub's branch as its own module) changes nothing when the losses are zero."""
    from synth.junction import SplitBore
    for s, kw in (("straight", {"x_split_mm": 34.0}), ("bulge", {"x_split_mm": 29.57}),
                  ("stub", {"x_split_mm": 34.0, "branch_xi": 0.0})):
        g = bore.recorded_geometry(s, "v3")
        ins = instrument.JetBoreInstrument(g, fs=FS)
        whole = _load_resonances(ins.load)
        split = _load_resonances(Series(ins.mouth, SplitBore(g, FS, **kw)))
        assert np.all(np.abs(CENT * np.log(split / whole)) < 6.0), (s, whole, split)


def test_lumped_elements_ring_at_helmholtz():
    m, c = 2000.0, 1e-11                     # kg/m^4, m^3/Pa
    f_ref = 1.0 / (2.0 * math.pi * math.sqrt(m * c))
    load = Series(Inertance(m, FS), Compliance(c, FS), Resistance(1e3))
    load.reset()
    n = FS
    q = np.zeros(n)
    # a pressure step across the network: solve A Q + B = p_drive
    for i in range(n):
        a, b = load.thevenin()
        qq = (1.0 - b) / a
        load.commit(qq, a * qq + b)
        q[i] = qq
    spec = np.abs(np.fft.rfft(q * np.hanning(n)))
    f = np.fft.rfftfreq(n, 1.0 / FS)
    f_pk = f[np.argmax(spec[5:]) + 5]
    warped = FS / math.pi * math.atan(math.pi * f_ref / FS)       # trapezoidal warping
    assert abs(f_pk - warped) <= 1.5 and abs(f_pk / f_ref - 1.0) < 0.01


def test_series_and_parallel():
    a, b = Series(Resistance(2.0), Resistance(3.0)).thevenin()
    assert (a, b) == (5.0, 0.0)
    a, b = Parallel(Resistance(2.0), Resistance(2.0)).thevenin()
    assert abs(a - 1.0) < 1e-12 and b == 0.0


def test_fused_kernel_is_the_generic_kernel():
    env = instrument.envelope(300.0, 0.08, FS, attack=0.005)
    i1 = instrument.JetBoreInstrument(plain_pipe(), fs=FS, noise=0.05)
    i1.load.reset()
    a = i1.jet._run_fused(i1.load, env, seed=3)
    i2 = instrument.JetBoreInstrument(plain_pipe(), fs=FS, noise=0.05)
    i2.load.reset()
    b = i2.jet._run(i2.load, env, seed=3)
    scale = np.max(np.abs(a["q"]))
    assert scale > 0
    assert np.max(np.abs(a["q"] - b["q"])) < 1e-9 * scale


def test_fused_kernel_is_the_generic_kernel_with_a_filtered_jet():
    env = instrument.envelope(400.0, 0.06, FS, attack=0.005)
    out = []
    for kernel in ("_run_fused", "_run"):
        ins = instrument.JetBoreInstrument(plain_pipe(), fs=FS, gain_model="lowpass", s_lp=0.3)
        ins.load.reset()
        out.append(getattr(ins.jet, kernel)(ins.load, env, seed=3)["q"])
    scale = np.max(np.abs(out[0]))
    assert scale > 0 and np.max(np.abs(out[0] - out[1])) < 1e-9 * scale


def test_jet_plays_the_first_register():
    ins = instrument.JetBoreInstrument(plain_pipe(), fs=FS)
    f1 = ins.bore.passive_resonances(300.0, 900.0)[0]
    out = ins.render(instrument.envelope(300.0, 0.5, FS, attack=0.005), seed=1, seed_hz=f1)
    f0, _ = f0_of(out["audio"], FS, 0.3, 0.5)
    assert abs(CENT * math.log(f0 / f1)) < 60.0
    st = f0 * ins.jet.W / out["u"][-1]
    assert 0.07 < st < 0.2
    assert np.std(out["p"][-4800:]) > 5.0                        # Pa: a real note


def test_jet_overblows_to_the_octave():
    ins = instrument.JetBoreInstrument(plain_pipe(), fs=FS)
    f1 = ins.bore.passive_resonances(300.0, 900.0)[0]
    out = ins.render(instrument.envelope(1600.0, 0.5, FS, attack=0.005), seed=1, seed_hz=2 * f1)
    f0, _ = f0_of(out["audio"], FS, 0.3, 0.5)
    assert abs(f0 / (2 * f1) - 1.0) < 0.03


def test_sample_rate_convergence():
    res = []
    for fs in (48000, 96000):
        ins = instrument.JetBoreInstrument(plain_pipe(), fs=fs)
        f1 = ins.bore.passive_resonances(300.0, 900.0)[0]
        out = ins.render(instrument.envelope(300.0, 0.4, fs, attack=0.005), seed=1, seed_hz=f1)
        res.append(f0_of(out["audio"], fs, 0.2, 0.4))
    (fa, ha), (fb, hb) = res
    assert abs(CENT * math.log(fa / fb)) < 5.0
    assert np.all(np.abs(np.array(ha[1:3]) - np.array(hb[1:3])) < 1.5)


def test_stub_takes_out_its_harmonic():
    """The jet model on the recorded Stub has a weaker third harmonic than on
    the Straight, everything else equal (the measured effect, in sign)."""
    h3 = {}
    for s in ("straight", "stub"):
        ins = instrument.JetBoreInstrument(bore.recorded_v2_geometry(s), fs=FS)
        f1 = ins.bore.passive_resonances(300.0, 900.0)[0]
        out = ins.render(instrument.envelope(300.0, 0.4, FS, attack=0.005), seed=1, seed_hz=f1)
        h3[s] = f0_of(out["window"], FS, 0.2, 0.4)[1][2]
    assert h3["stub"] < h3["straight"] - 3.0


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
