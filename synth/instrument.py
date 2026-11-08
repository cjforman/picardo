"""instrument.py: assemble modules into an instrument, render it, radiate it.

The jet-on-bore instrument (step 2 of the brief) is

    JetDrive  ->  Series( Parallel(Inertance(mouth), Resistance(mouth radiation)),
                          Reflectance(bore) )

and the sound at the microphone is the sum of two monopoles, the window
(volume flow -Q out of the pipe) and the foot (U_foot = H_foot Q, from the
bore's chain matrix), each p = rho/(4 pi r) dU/dt delayed by r/c.  Open
finger holes would add monopoles of their own; D5 has none open.
"""
import math
import wave

import numpy as np

from . import bore as bore_mod
from .core import Inertance, Parallel, Reflectance, Resistance, Series
from .jet import JetDrive


def envelope(level, duration, fs, attack=0.02, release=0.0, shape=None):
    """A blowing-pressure envelope: raised-cosine attack to ``level`` (Pa),
    hold, optional release.  ``shape`` (array of 0..1 over the note) overrides
    the hold, for crescendos."""
    n = int(round(duration * fs))
    env = np.full(n, float(level))
    na = max(1, int(attack * fs))
    env[:na] *= 0.5 * (1.0 - np.cos(math.pi * np.arange(na) / na))
    if shape is not None:
        env *= np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(shape)), shape)
    if release > 0:
        nr = int(release * fs)
        env[-nr:] *= 0.5 * (1.0 + np.cos(math.pi * np.arange(nr) / nr))
    return env


class JetBoreInstrument:
    def __init__(self, geom, fs=48000, refl_length_s=0.04, junction=None, **jet_params):
        """``junction``: None for the linear bore, or the keyword arguments of
        junction.SplitBore (x_split_mm, xi_plus, xi_minus, branch_xi) to cut
        the bore there and add nonlinear losses.  The radiation still uses the
        linear bore's foot transfer."""
        self.geom = bore_mod.load_geometry(geom)
        self.fs = fs
        self.bore = bo = bore_mod.Bore(self.geom)
        self.mouth = Parallel(Inertance(bo.mouth_inertance(), fs), Resistance(bo.mouth_radiation_resistance()))
        if junction is None:
            self.refl = Reflectance(bo.impedance, bo.zc, fs, length_s=refl_length_s)
        else:
            from .junction import SplitBore
            self.refl = SplitBore(self.geom, fs, refl_length_s=refl_length_s, **junction)
        self.load = Series(self.mouth, self.refl)
        self.jet = JetDrive(bo.flue(), bo.rho, fs, **jet_params)

    def render(self, pressure, seed=0, seed_hz=None, supply=None):
        """``pressure``: blowing pressure in Pa per sample (see envelope()).
        ``seed_hz``: nudge the jet at this frequency at the start to choose a
        regime (None: let the attack choose)."""
        self.load.reset()
        out = self.jet.run(self.load, np.asarray(pressure, float), seed=seed, seed_hz=seed_hz, supply=supply)
        rad = radiate(out["q"], self.fs, self.bore, self.geom.get("mic", {}))
        out.update(rad)
        out["fs"] = self.fs
        return out


def radiate(q, fs, bore, mic):
    """Pressure at the microphone from the window and foot monopoles: a dict
    with ``window`` and ``foot`` (each source alone) and ``audio`` (their
    coherent sum at the mic distances, what the WAV holds).  The spectral
    comparison with recordings uses the power sum of the two
    (``measure.levels_pair``): the interference between them at one point
    depends on a mic position we do not know and on the room, and a power sum
    is the average over positions."""
    r_w = mic.get("r_window_m", 0.4)
    r_f = mic.get("r_foot_m", 0.48)
    n = len(q)
    nfft = 1 << int(math.ceil(math.log2(2 * n)))
    f = np.fft.rfftfreq(nfft, 1.0 / fs)
    qf = np.fft.rfft(q, nfft)
    hf = bore.foot_transfer_grid(nfft, fs)
    w = 2.0 * math.pi * f
    c = bore.c
    k = bore.rho / (4.0 * math.pi) * 1j * w * qf
    pw = -k * np.exp(-1j * w * r_w / c) / r_w
    pfoot = k * hf * np.exp(-1j * w * r_f / c) / r_f
    return {"window": np.fft.irfft(pw, nfft)[:n], "foot": np.fft.irfft(pfoot, nfft)[:n],
            "audio": np.fft.irfft(pw + pfoot, nfft)[:n]}


def write_wav(path, x, fs, peak_dbfs=-1.0):
    """16-bit mono WAV, normalised to ``peak_dbfs``; returns the gain applied."""
    x = np.asarray(x, float)
    peak = np.max(np.abs(x)) or 1.0
    g = 10 ** (peak_dbfs / 20.0) / peak
    data = np.clip(np.round(x * g * 32767), -32768, 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(int(fs))
        w.writeframes(data.tobytes())
    return g
