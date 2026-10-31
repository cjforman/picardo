"""Checks for bore1d: the plain tube against the textbook open-open pipe, hole
behaviour in the right direction, and the design hitting its targets."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bore1d  # noqa: E402


def test_plain_tube_matches_open_open_pipe():
    fl = bore1d.Flute(13.5, 3.25, 270.0, [], mouth_corr_mm=22.0, temp_c=25.0)
    res = fl.resonances(set())
    ideal = fl.c / (2.0 * (fl.length + fl.mouth_corr + 0.6133 * fl.a))
    # the boundary layer slows the wave by about 1 % at this bore, so the
    # lossy model sits 10 to 20 cents under the lossless formula
    assert -25 < bore1d.cents(res[0], ideal) < 0
    assert abs(bore1d.cents(res[1], 2 * ideal)) < 30      # second mode near the octave


def test_opening_a_hole_raises_the_pitch():
    closed = bore1d.Flute(13.5, 3.25, 270.0, [(200.0, 7.0)], 22.0).first(set())
    opened = bore1d.Flute(13.5, 3.25, 270.0, [(200.0, 7.0)], 22.0).first({0})
    assert opened > closed * 1.05
    # a smaller hole raises it less
    small = bore1d.Flute(13.5, 3.25, 270.0, [(200.0, 5.0)], 22.0).first({0})
    assert closed < small < opened


def test_design_hits_targets():
    d = bore1d.design(13.5, 2.75, [6, 7, 7.5, 5, 8.5, 8], 22.0, 25.0, log=lambda *a: None)
    for row in d["notes"]:
        assert abs(row["f1_cents"]) < 2.0
    xs = [h["x_from_labium_mm"] for h in d["holes"]]
    assert xs == sorted(xs)
    assert 240 < d["length_labium_to_foot_mm"] < 300
