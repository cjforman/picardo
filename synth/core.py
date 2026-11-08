"""core.py: the time-domain building blocks of the modular synth.

Every acoustic module is a one-port seen through its *Thevenin equivalent
for the current sample*: before the sample is solved it reports (A, B) such
that its pressure this sample will be p = A Q + B for whatever volume flow Q
the solver gives it (A is an impedance, B what its history contributes),
and after the solve it is told (Q, p) and updates its state.  Series and
parallel connections of such one-ports are again one-ports of the same
kind, so a network of linear modules collapses, each sample, to a single
(A, B) that a nonlinear source (a jet, a reed) solves against with one
scalar equation.  This is the companion-model idea of circuit simulators,
with the trapezoidal rule for the lumped elements and a reflection function
(impedance convolution) for the distributed ones.

Modules that are coupled only through a delay of at least one sample (a
waveguide, a feedback tube, a control tap) never need a simultaneous solve,
so an instrument is a list of such local solves stepped in order.

Units: SI.  Pressure in Pa, volume flow in m^3/s, impedance in Pa s/m^3.
"""
import math

import numpy as np


class Element:
    """A linear one-port.  Subclasses implement thevenin() and commit()."""

    def reset(self):
        pass

    def thevenin(self):
        """(A, B) for this sample: p = A Q + B."""
        raise NotImplementedError

    def commit(self, q, p):
        """Accept this sample's flow and pressure; advance one sample."""
        raise NotImplementedError


class Resistance(Element):
    def __init__(self, r):
        self.r = float(r)

    def thevenin(self):
        return self.r, 0.0

    def commit(self, q, p):
        pass


class Inertance(Element):
    """p = M dQ/dt, trapezoidal: p_n + p_{n-1} = (2M/T)(Q_n - Q_{n-1})."""

    def __init__(self, m, fs):
        self.a = 2.0 * float(m) * fs
        self.reset()

    def reset(self):
        self.q1 = 0.0
        self.p1 = 0.0

    def thevenin(self):
        return self.a, -self.a * self.q1 - self.p1

    def commit(self, q, p):
        self.q1, self.p1 = q, p


class Compliance(Element):
    """Q = C dp/dt, trapezoidal: Q_n + Q_{n-1} = (2C/T)(p_n - p_{n-1})."""

    def __init__(self, c, fs):
        self.a = 1.0 / (2.0 * float(c) * fs)
        self.reset()

    def reset(self):
        self.q1 = 0.0
        self.p1 = 0.0

    def thevenin(self):
        return self.a, self.a * self.q1 + self.p1

    def commit(self, q, p):
        self.q1, self.p1 = q, p


class Series(Element):
    """One-ports sharing one flow; their pressures add."""

    def __init__(self, *elements):
        self.elements = list(elements)

    def reset(self):
        for e in self.elements:
            e.reset()

    def thevenin(self):
        self._ab = [e.thevenin() for e in self.elements]
        return sum(a for a, _ in self._ab), sum(b for _, b in self._ab)

    def commit(self, q, p):
        for e, (a, b) in zip(self.elements, self._ab):
            e.commit(q, a * q + b)


class Parallel(Element):
    """One-ports sharing one pressure; their flows add.  Every member must have
    a non-zero impedance A (no ideal pressure sources)."""

    def __init__(self, *elements):
        self.elements = list(elements)

    def reset(self):
        for e in self.elements:
            e.reset()

    def thevenin(self):
        self._ab = [e.thevenin() for e in self.elements]
        y = sum(1.0 / a for a, _ in self._ab)
        s = sum(b / a for a, b in self._ab)
        return 1.0 / y, s / y

    def commit(self, q, p):
        for e, (a, b) in zip(self.elements, self._ab):
            e.commit((p - b) / a, p)


class Reflectance(Element):
    """A linear one-port given by its input impedance Z(f), run as a reflection
    function: with a reference impedance Zc, p = p+ + p-, Zc Q = p+ - p-, and
    p-(n) = sum_k r(k) p+(n - k) with r the inverse FFT of (Z - Zc)/(Z + Zc).
    For a bore Zc is its characteristic impedance, so r is short: one round
    trip with its losses, plus the echoes of whatever is inside.

    ``impedance`` is a callable f -> Z(f) (complex, numpy) or an array on the
    grid ``np.fft.rfftfreq(n_fft, 1/fs)``.  ``length_s`` truncates r with a
    half-Hann taper over its last quarter; ``taper_from`` rolls the reflection
    coefficient to zero above that fraction of the Nyquist frequency, where
    the 1D models stop meaning anything and aliasing would otherwise leak in.
    """

    def __init__(self, impedance, zc, fs, length_s=0.04, n_fft=1 << 15, taper_from=0.75):
        self.zc = float(zc)
        self.fs = fs
        f = np.fft.rfftfreq(n_fft, 1.0 / fs)
        if callable(impedance):
            f_eval = f.copy()
            f_eval[0] = 0.5 * f[1]                     # the 1D loss model is singular at DC
            z = impedance(f_eval)
        else:
            z = np.asarray(impedance, complex)
        refl = (z - self.zc) / (z + self.zc)
        fn = f / (0.5 * fs)
        roll = np.where(fn < taper_from, 1.0,
                        0.5 * (1.0 + np.cos(math.pi * np.clip((fn - taper_from) / (1.0 - taper_from), 0, 1))))
        r = np.fft.irfft(refl * roll, n_fft)
        n = int(round(length_s * fs))
        self.noncausal = float(np.sum(r[n_fft - n // 4:] ** 2) / np.sum(r ** 2))
        r = r[:n].copy()
        k0 = 3 * n // 4
        r[k0:] *= 0.5 * (1.0 + np.cos(math.pi * np.arange(n - k0) / (n - k0)))
        self.r = r
        self.r0 = float(r[0])
        self.k = n
        self._rrev = r[1:][::-1].copy()               # r[n-1] ... r[1], oldest-first
        self.reset()

    def reset(self):
        self.buf = np.zeros(2 * self.k)                # p+ history, each sample stored twice
        self.pos = 0                                   # where p+(n) will go

    def thevenin(self):
        # p+(n-k+1) ... p+(n-1), oldest first, as one contiguous slice
        i = self.pos
        h = float(np.dot(self._rrev, self.buf[i + 1:i + self.k]))
        self._h = h
        r0 = self.r0
        return self.zc * (1.0 + r0) / (1.0 - r0), 2.0 * h / (1.0 - r0)

    def commit(self, q, p):
        pp = 0.5 * (p + self.zc * q)
        i = self.pos
        self.buf[i] = pp
        self.buf[i + self.k] = pp
        self.pos = (i + 1) % self.k

    def impedance_check(self, f):
        """The impedance the truncated reflection function actually represents."""
        w = 2.0 * math.pi * np.asarray(f, float) / self.fs
        rf = np.array([np.sum(self.r * np.exp(-1j * wi * np.arange(self.k))) for wi in w])
        return self.zc * (1.0 + rf) / (1.0 - rf)


def solve_quadratic_loss(a, c, k):
    """Root of k Q|Q| + a Q + c = 0 with a > 0, k >= 0 (a quadratic loss in
    series with a Thevenin load): the unique real root, sign opposite to c."""
    if k <= 0.0:
        return -c / a
    return -2.0 * c / (a + math.sqrt(a * a + 4.0 * k * abs(c)))
