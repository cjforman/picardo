"""branches.py: side branches that plug into junction.SplitBore's node
(catalogue B8, D1, D3 and the lyrebird's second source).

    MembranePort   B8: a slack film over a side hole (dizi membrane): a neck,
                   a film with a soft stiffness that hardens when the film goes
                   taut (the buzz); it radiates its own volume flow.
    FeedbackTube   D1, D3: a tube from the bore to the windway, closed at its
                   far end; its far-end pressure is the jet's supply
                   modulation; an asymmetric entrance loss stands for a Tesla
                   valve in it.
    FreeReedPort   the lyrebird's lesson: a self-pitched free reed, blown from
                   the mouth through its own chamber, injecting into the bore.

Each is a core.Element (thevenin / commit), so the node solves it like any
linear branch; their nonlinearities are handled explicitly (the film's
stiffness linearised about the previous sample, the free reed run one
sample ahead as a flow source).
"""
import math

import numpy as np

from .core import Element
from .junction import _Delay
from .sources import FreeReed


class MembranePort(Element):
    """Neck (a hole of diameter d through a wall t) plus a film over it.
    Acoustic mass M = rho (t + 0.85 d) / S + sigma / S, resistance R from the
    film's damping, volume displacement V of the film with stiffness K1 while
    slack and K1 + K2 beyond |V| > V_slack (taut: the buzz).

        p = M dQ/dt + R Q + k(V),   dV/dt = Q

    Backward Euler for the mass, the spring linearised about V of the
    previous sample: A = M fs + R + k'(V) / fs, B = -M fs Q_prev + k(V)."""

    def __init__(self, fs, hole_d=0.006, wall=0.00275, sigma=0.02, f_film=400.0, q_film=4.0,
                 slack_um=60.0, taut_ratio=200.0, rho=1.18):
        s = math.pi * hole_d ** 2 / 4.0
        self.fs = fs
        self.m = rho * (wall + 0.85 * hole_d) / s + sigma / s
        w = 2.0 * math.pi * f_film
        self.k1 = self.m * w * w                    # f_film is the slack film's resonance with the neck
        self.k2 = taut_ratio * self.k1
        self.r = self.m * w / q_film
        self.v_slack = slack_um * 1e-6 * s * 0.5    # volume of a 0.5-shaped bulge of that height
        self.reset()

    def reset(self):
        self.q1 = 0.0
        self.v = 0.0
        self.flow = []

    def _k(self, v):
        if abs(v) <= self.v_slack:
            return self.k1 * v, self.k1
        return self.k1 * v + self.k2 * (abs(v) - self.v_slack) * math.copysign(1.0, v), self.k1 + self.k2

    def thevenin(self):
        f, kd = self._k(self.v)
        self._a = self.m * self.fs + self.r + kd / self.fs
        return self._a, -self.m * self.fs * self.q1 + f

    def commit(self, q, p):
        self.q1 = q
        self.v += q / self.fs
        self.flow.append(q)


class FeedbackTube(Element):
    """A tube of length L and diameter d from the bore (this end) to the windway
    (the far end, nearly closed: the windway is a narrow, stiff channel).
    Lossless waveguide with a lumped loss per pass; the far-end pressure
    p_end = 2 a (closed end) is what feeds the jet's supply through a gain g
    (the fraction that reaches the flue exit, unknown).  ``xi_in`` and
    ``xi_out`` are the entrance's separation losses into and out of the tube
    (unequal: a Tesla valve).  ``end="open"`` makes the far end a pressure
    release instead (an open side tube, p_end = 0)."""

    def __init__(self, fs, length=0.12, diameter=0.004, loss=0.97, rho=1.18, c=346.0, end="closed"):
        self.s = math.pi * diameter ** 2 / 4.0
        self.zc = rho * c / self.s
        d = length / c * fs
        self.out = _Delay(d)                        # toward the far end
        self.back = _Delay(d)                       # returning
        self.loss = loss
        self.r_end = 1.0 if end == "closed" else -1.0
        self.p_end = 0.0
        self.reset()

    def reset(self):
        self.out.reset()
        self.back.reset()
        self.p_end = 0.0

    def thevenin(self):
        self._b = self.back.read()                  # read before this sample's reflection is written
        a_far = self.out.read()                     # arriving at the far end now
        self.p_end = (1.0 + self.r_end) * a_far     # 2a at a closed end, 0 at an open one
        self.back.write(self.r_end * self.loss * a_far)   # reflected, with this pass's loss
        return self.zc, 2.0 * self._b

    def commit(self, q, p):
        self.out.write(self.loss * 0.5 * (p + self.zc * q))

    def supply(self, gain):
        return lambda: gain * self.p_end


class FreeReedPort(Element):
    """A free reed (sources.FreeReed) blown from the mouth through its own
    chamber, whose slot opens into the bore at the node.  The tongue moves
    with the node pressure of the previous sample; the slot flow, which
    depends steeply on the node pressure once the tongue is out of the slot,
    is linearised about it and handed to the node as a Norton source,
    q = q0 - g (p - p_prev), so it is solved with the node (a one-sample-late
    flow source runs away at the Nyquist frequency)."""

    def __init__(self, fs, pressure, gate=1.0, rho=1.18, c=346.0, **reed_params):
        self.reed = FreeReed(fs, rho=rho, c=c, **reed_params)
        self.pressure = np.asarray(pressure, float) * gate
        self.reset()

    def reset(self):
        self.reed.reset()
        self.reed.y = 1e-6
        self.i = 0
        self.p_prev = 0.0
        self.flow = []

    def thevenin(self):
        r = self.reed
        P = self.pressure[min(self.i, len(self.pressure) - 1)]
        pd = self.p_prev
        p, dt = r.p, 1.0 / r.fs
        w1 = 2.0 * math.pi * r.f1
        acc = -(w1 / p["q_r"]) * r.v - w1 * w1 * r.y + (r.pc - pd) * r.s_t / r.m_t
        u_gap = math.sqrt(2.0 * max(r.pc - pd, 0.0) / r.rho)
        flutter = p["flutter"] * u_gap / p["length"]
        acc += flutter * r.v if abs(r.y) < p["plate"] else -flutter * r.v
        r.v += dt * acc
        r.y += dt * r.v
        area = r.a_leak + r.perim * max(0.0, abs(r.y) - p["plate"])
        dp = r.pc - pd
        qs = math.copysign(area * math.sqrt(2.0 * abs(dp) / r.rho), dp)
        self._area, self._P = area, P
        self._q0 = qs + r.s_t * r.v
        self._g = max(area / (r.rho * max(math.sqrt(2.0 * abs(dp) / r.rho), 1.0)), 1e-12)   # dq/d(p_c - p)
        # branch flow out of the node is -q = -q0 + g (p - p_prev):  p = Q_b / g + p_prev + q0 / g
        return 1.0 / self._g, pd + self._q0 / self._g

    def commit(self, q, p):
        r = self.reed
        q_inj = self._q0 - self._g * (p - self.p_prev)          # = -q, the flow the reed puts in
        qs = q_inj - r.s_t * r.v
        r.pc += (1.0 / r.fs) * ((self._P - r.pc) / r.p["r_in"] - qs - r.s_t * r.v) / r.comp
        self.p_prev = p
        self.i += 1
        self.flow.append(q_inj)
