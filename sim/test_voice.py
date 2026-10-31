"""Checks for voice.py: the stub resonates where a quarter-wave stub should,
the elements leave a plain tube unchanged when absent, the stub notches the
harmonic it is tuned to, and a small bulge near the mouth barely moves D5."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bore1d  # noqa: E402
import voice  # noqa: E402


def test_stub_is_quarter_wave():
    c, rho = bore1d.sound_speed(25.0), bore1d.air_density(25.0)
    b, t, L = 0.004, 0.002, 0.050
    f = voice.stub_resonance(b, t, b, L, c, rho)
    ideal = c / (4.0 * (L + t + 0.6 * b))
    assert -30 < bore1d.cents(f, ideal) < 0      # the boundary layer slows the wave


def test_no_elements_matches_bore1d():
    base = bore1d.Flute(13.5, 2.75, 263.2, [(115.9, 6.0), (221.8, 8.0)], 22.0)
    same = voice.VoiceFlute(13.5, 2.75, 263.2, [(115.9, 6.0), (221.8, 8.0)], 22.0)
    for holes in (set(), {1}, {0, 1}):
        assert abs(bore1d.cents(same.first(holes), base.first(holes))) < 0.5


def test_stub_notches_its_harmonic():
    plain = voice.VoiceFlute(13.5, 2.75, 263.2, [], 22.0)
    f1 = plain.first(set())
    c, rho = plain.c, plain.rho
    L = bore1d.bisect(lambda l: voice.stub_resonance(0.002, 0.002, 0.002, l / 1000.0, c, rho),
                      15.0, 120.0, 3 * f1, tol=0.02)
    stubbed = voice.VoiceFlute(13.5, 2.75, 263.2, [], 22.0, branch=(34.0, 4.0, 2.0, 4.0, L))
    f1s = stubbed.first(set())
    assert -40 < bore1d.cents(f1s, f1) < 0
    drop = stubbed.admittance_db(np.array([3 * f1s]), set())[0] - plain.admittance_db(np.array([3 * f1]), set())[0]
    assert drop < -10.0


def test_small_bulge_near_mouth_barely_moves_d5():
    plain = voice.VoiceFlute(13.5, 2.75, 263.2, [], 22.0)
    bulged = voice.VoiceFlute(13.5, 2.75, 263.2, [], 22.0, bulge=(34.0, 5.4, 17.0, 1.75))
    assert abs(bore1d.cents(bulged.first(set()), plain.first(set()))) < 10
