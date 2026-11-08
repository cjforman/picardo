"""sources.py: the catalogue's sound sources beyond the flue jet
(notes/mechanism_catalogue.md, section A), as time-domain modules.

Each source solves against the Thevenin equivalent (A, B) of its load each
sample, like JetDrive, or runs free and radiates on its own (Aeolian, noise).
Grades as in the catalogue: none of these is measured here.

    PressureValve   A2, A3: single reed (inward striking), lips (outward), sideways valve
    FreeReed        A7: a tongue through a slot, self-pitched, with an upstream chamber
    WakeOscillator  A4: Aeolian tone of a strand (Facchinetti wake oscillator) and the
                    strand's own bending mode
    noise_port      A8: turbulent hiss, band-limited around 0.2 U / slit width
    TwinJet         C2: two flues into one window

Units SI.  The valve's and the free reed's mechanics are integrated by
semi-implicit Euler with the bore pressure of the previous sample (one
sample of delay in the coupling, 21 us at 48 kHz: well under a period of
any mode used here).
"""
import math

import numpy as np

from . import bore as bore_mod
from .core import Reflectance


def _sqrt_flow(k2, a, d0):
    """Q with Q|Q| = k2 (d0 - a Q): the flow through an orifice of
    'conductance' k2 = (area^2 2/rho) into a Thevenin load (a), with d0 the
    pressure difference the load would leave at zero flow."""
    if k2 <= 0.0:
        return 0.0
    s = math.sqrt(k2 * k2 * a * a + 4.0 * k2 * abs(d0))
    return math.copysign(2.0 * k2 * abs(d0) / (k2 * a + s), d0)


class ClosedEndBore:
    """A body driven at a closed end (reed or lips): a mouthpiece modelled as a
    cylinder of the bore's diameter and an effective length (as sim/reed.py),
    then the body of ``geom`` from its labium plane on.  Provides the
    impedance seen by the valve and the transfer to the foot flow."""

    def __init__(self, geom, mouthpiece_mm=50.0, mouthpiece_d_mm=None):
        import bore1d
        self.geom = bore_mod.load_geometry(geom)
        self.body = bore_mod.Bore(self.geom)
        self.c, self.rho = self.body.c, self.body.rho
        self.a_mp = (mouthpiece_d_mm or self.geom["bore"]["d_mm"]) / 2000.0
        self.l_mp = mouthpiece_mm / 1000.0
        self.zc = self.rho * self.c / (math.pi * self.a_mp ** 2)
        self._cyl = bore1d.cylinder
        self._mul = bore1d.mat_mul

    def _chain(self, f):
        w = 2.0 * math.pi * np.asarray(f, float)
        (A, B, C, D), zl = self.body.flute.bore_chain(f, self.body.open_holes)
        mp = self._cyl(w, self.l_mp, self.a_mp, self.c, self.rho)
        return self._mul(mp, (A, B, C, D)), zl

    def impedance(self, f):
        (A, B, C, D), zl = self._chain(f)
        return (A * zl + B) / (C * zl + D)

    def foot_transfer(self, f):
        (A, B, C, D), zl = self._chain(f)
        return 1.0 / (C * zl + D)

    def resonances(self, f_lo=80.0, f_hi=3000.0, step=0.5):
        """Impedance maxima: where a pressure-controlled valve plays."""
        f = np.arange(f_lo, f_hi, step)
        g = np.abs(self.impedance(f))
        i = np.where((g[1:-1] > g[:-2]) & (g[1:-1] >= g[2:]))[0] + 1
        return [float(f[k]) for k in i]

    def reflectance(self, fs, length_s=0.06):
        return Reflectance(self.impedance, self.zc, fs, length_s=length_s)


VALVE_KINDS = {"inward": (-1.0, 1.0), "outward": (1.0, -1.0), "sideways": (1.0, 1.0)}

REED_DEFAULTS = {"kind": "inward", "f_r": 2500.0, "q_r": 3.0, "mu": 0.03, "width": 0.012,
                 "x0": 0.0004, "s_r": 1.0e-4}
LIP_DEFAULTS = {"kind": "sideways", "f_r": 300.0, "q_r": 3.0, "mu": 1.5, "mu_ref_hz": 300.0, "width": 0.010,
                "x0": 0.0001, "s_r": 0.0}
LIP_TUNE = 1.15
# Lips as a sideways (+,+) valve, the behaviour Cullen et al. (2000) and
# Yoshikawa (1995) measured near threshold: the player sets f_r about 15 %
# above the bore resonance wanted (LIP_TUNE) and the note sits within about
# 50 cents of it on the middle modes, 1 to 2.5 semitones flat of it on the
# broad first peak (that note bends).  mu 1.5 kg/m2 at 300 Hz, falling as
# 1/f_r as the lips tighten, and Q 3 keep the mean flow at 0.05 to 0.4 L/s at
# 3 kPa, a brass player's.  The one-mass outward-striking valve (kind
# "outward") is kept, but with its swept flow energy-consistent it hardly
# sustains the upper modes; earlier it played them only because the swept
# flow had the wrong sign and pumped energy in.


class PressureValve:
    """One-mass pressure-controlled valve (Fletcher 1993; Wilson and Beavers
    1974 for the reed): opening x with

        x'' + (w_r / Q_r) x' + w_r^2 (x - x0) = (s_up P + s_dn p) / mu
        Q = width x sqrt(2 |P - p| / rho) sgn(P - p)  -  s_r x'

    P the mouth pressure, p the pressure in the mouthpiece (the load's), mu
    the mass per unit area, (s_up, s_dn) the signs of Fletcher's
    classification: inward (-1, +1), the reed, closed by the mouth;
    outward (+1, -1), the lips; sideways (+1, +1).  The valve beats: x stops
    at 0.  s_r x' is the flow the moving valve sweeps (reed area)."""

    def __init__(self, fs, rho=1.18, **params):
        p = dict(REED_DEFAULTS if params.get("kind", "inward") == "inward" else LIP_DEFAULTS)
        p.update(params)
        self.p = p
        self.fs = fs
        self.rho = rho
        self.s_up, self.s_dn = VALVE_KINDS[p["kind"]]

    def run(self, load, pressure, f_r=None, seed=0):
        """``pressure`` the mouth pressure per sample; ``f_r`` optional array of
        the valve's resonance per sample (the player's lip tension)."""
        p = self.p
        n = len(pressure)
        dt = 1.0 / self.fs
        w0 = 2.0 * math.pi * p["f_r"]
        g = w0 / p["q_r"]
        mu, x0, sr = p["mu"], p["x0"], p["s_r"]
        mu_ref = p.get("mu_ref_hz")                 # lips: mass per area mu at mu_ref_hz, falling as 1/f_r
        w_ref = 2.0 * math.pi * mu_ref if mu_ref else None
        if w_ref:
            mu = p["mu"] * w_ref / w0
        kk = p["width"] ** 2 * 2.0 / self.rho
        su, sd = self.s_up, self.s_dn
        rng = np.random.default_rng(seed)
        kick = 1e-7 * rng.standard_normal(n)
        pressure = np.asarray(pressure, float).tolist()
        fr = None if f_r is None else (2.0 * math.pi * np.asarray(f_r, float)).tolist()
        q, pl, xs = [0.0] * n, [0.0] * n, [0.0] * n
        x, v, pb = x0, 0.0, 0.0
        for i in range(n):
            P = pressure[i]
            if fr is not None:
                w0 = fr[i]
                g = w0 / p["q_r"]
                if w_ref:
                    mu = p["mu"] * w_ref / w0
            acc =-g * v - w0 * w0 * (x - x0) + (su * P + sd * pb) / mu
            v += dt * acc
            x += dt * v + kick[i]
            if x < 0.0:
                x, v = 0.0, max(v, 0.0)
            a, b = load.thevenin()
            qsw = -sd * sr * v                      # a reed opens away from the bore, lips into it
            d0 = P - b - a * qsw
            qf = _sqrt_flow(kk * x * x, a, d0)
            qq = qf + qsw
            pb = a * qq + b
            load.commit(qq, pb)
            q[i], pl[i], xs[i] = qq, pb, x
        return {"q": np.array(q), "p": np.array(pl), "x": np.array(xs)}


FREE_REED_PLA = {"length": 0.014, "width": 0.003, "thick": 0.0006, "E": 3.5e9, "rho_s": 1240.0,
                 "q_r": 30.0, "gap": 0.00015, "plate": 0.0006, "chamber_cm3": 60.0, "r_in": 2.0e6,
                 "flutter": 0.1}
FREE_REED_BRASS = dict(FREE_REED_PLA, E=110e9, rho_s=8500.0, thick=0.0003, q_r=300.0, gap=0.00005)


class FreeReed:
    """A free reed: a cantilever tongue in a slot, pitched by its own first
    bending mode f1 = 0.162 (t / L^2) sqrt(E / rho_s), fed from a small chamber
    that the player blows into through a resistance r_in (the lips, a
    channel).  The swept volume of the tongue modulates the chamber pressure,
    the instability that drives it (St Hilaire, Wilson, Beavers 1971):

        y'' + (w1/Q) y' + w1^2 y = (p_c - p_d) S_t / m_t
        C dp_c/dt = (P - p_c) / r_in - Q_slot - S_t y'
        Q_slot = A(y) sqrt(2 |p_c - p_d| / rho) sgn,  A(y) = A_leak + perimeter max(0, |y| - plate)

    p_d downstream: the bore through a Thevenin load, or free air (0).

    That reduced model alone has no negative damping (the chamber only adds
    stiffness or damping), so the flow force in the gap that real free reeds
    oscillate by (aeroelastic flutter; Millot and Baumann 2007 model it in
    detail) is added phenomenologically: while the tongue is inside the slot
    the gap flow pushes it on, kappa u_gap / L times its velocity, and once
    out it damps it by the same amount, which limits the swing to about the
    slot's depth.  kappa = 0.1 puts a PLA tongue's threshold at a few hundred
    pascals.  Grade X: the threshold and the amplitude are assumptions."""

    def __init__(self, fs, rho=1.18, c=346.0, **params):
        p = dict(FREE_REED_PLA)
        p.update(params)
        self.p = p
        self.fs, self.rho = fs, rho
        L, w, t = p["length"], p["width"], p["thick"]
        self.f1 = 0.1615 * t / (L * L) * math.sqrt(p["E"] / p["rho_s"])
        self.m_t = 0.25 * p["rho_s"] * L * w * t            # modal mass of the first mode
        self.s_t = 0.4 * L * w                              # its effective swept area
        self.a_leak = p["gap"] * (w + 2.0 * L)
        self.perim = w + 2.0 * L
        self.comp = p["chamber_cm3"] * 1e-6 / (rho * c * c)
        self.reset()

    def reset(self):
        self.y = 0.0
        self.v = 0.0
        self.pc = 0.0
        self.pd = 0.0

    def step(self, P, a=None, b=None):
        """One sample.  With a load (a, b) the downstream pressure is solved
        with the flow; without, p_d = 0.  Returns the volume flow out of the
        slot (into the load or the air)."""
        p, dt = self.p, 1.0 / self.fs
        w1 = 2.0 * math.pi * self.f1
        acc = -(w1 / p["q_r"]) * self.v - w1 * w1 * self.y + (self.pc - self.pd) * self.s_t / self.m_t
        u_gap = math.sqrt(2.0 * max(self.pc - self.pd, 0.0) / self.rho)
        flutter = p["flutter"] * u_gap / p["length"]
        acc += flutter * self.v if abs(self.y) < p["plate"] else -flutter * self.v
        self.v += dt * acc
        self.y += dt * self.v
        area = self.a_leak + self.perim * max(0.0, abs(self.y) - p["plate"])
        kk = area * area * 2.0 / self.rho
        qsw = self.s_t * self.v
        if a is None:
            dp = self.pc
            qs = math.copysign(math.sqrt(kk * abs(dp)), dp)
            self.pd = 0.0
        else:
            d0 = self.pc - b - a * qsw
            qs = _sqrt_flow(kk, a, d0)
            self.pd = a * (qs + qsw) + b
        self.pc += dt * ((P - self.pc) / p["r_in"] - qs - qsw) / self.comp
        return qs + qsw

    def run_free(self, pressure, kick=1e-6):
        self.reset()
        self.y = kick
        return np.array([self.step(P) for P in np.asarray(pressure, float)])


class WakeOscillator:
    """Aeolian tone of one strand in a flow U (Facchinetti, de Langre,
    Biolley 2004): a van der Pol wake variable qw driven by the strand's
    acceleration, the strand a damped oscillator driven by the lift.

        qw'' + eps Wf (qw^2 - 1) qw' + Wf^2 qw = (A / D) y''      Wf = 2 pi St U / D
        y'' + 2 zeta ws y' + ws^2 y = F / m,   F = 0.5 rho U^2 D l (CL0 / 2) qw

    The radiated dipole pressure is dF/dt / (4 pi c r).  The strand is
    clamped at both ends, first mode ws = (4.730^2 / L^2) sqrt(E I / (rho_s A)).
    Integrated with substeps (the shedding of a thin strand runs at 10 kHz)."""

    def __init__(self, fs, diameter, length, rho=1.18, c=346.0, E=3.5e9, rho_s=1240.0, zeta=0.01,
                 st=0.2, eps=0.3, a_coup=12.0, cl0=0.3, span=None, sub=8):
        self.fs, self.sub = fs, sub
        self.D, self.L = diameter, length
        self.rho, self.c, self.st, self.eps, self.A, self.cl0 = rho, c, st, eps, a_coup, cl0
        self.span = span if span is not None else min(length, 10e-3)   # length that sits in the flow
        r = diameter / 2.0
        self.m = rho_s * math.pi * r * r * length * 0.5                   # modal mass
        self.ws = 4.730 ** 2 / length ** 2 * math.sqrt(E * math.pi * r ** 4 / 4.0 / (rho_s * math.pi * r * r))
        self.zeta = zeta

    def f_strand(self):
        return self.ws / (2.0 * math.pi)

    def run(self, u_flow, r_mic=0.4):
        """``u_flow`` flow speed per sample.  Returns (pressure at r_mic, the
        shedding frequency St U / D per sample, the strand displacement)."""
        dt = 1.0 / (self.fs * self.sub)
        qw, qv, y, yv = 0.01, 0.0, 0.0, 0.0
        out = np.zeros(len(u_flow))
        ys = np.zeros(len(u_flow))
        f_prev = 0.0
        D = self.D
        for i, U in enumerate(np.asarray(u_flow, float)):
            wf = 2.0 * math.pi * self.st * max(U, 0.0) / D
            fl = 0.5 * self.rho * U * U * D * self.span * self.cl0 / 2.0
            for _ in range(self.sub):
                F = fl * qw
                ya = F / self.m - 2.0 * self.zeta * self.ws * yv - self.ws ** 2 * y
                yv += dt * ya
                y += dt * yv
                qa = -self.eps * wf * (qw * qw - 1.0) * qv - wf * wf * qw + self.A / D * ya
                qv += dt * qa
                qw += dt * qv
            F = fl * qw
            out[i] = (F - f_prev) * self.fs / (4.0 * math.pi * self.c * r_mic)
            f_prev = F
            ys[i] = y
        return out, self.st * np.asarray(u_flow, float) / D, ys


def noise_port(u_flow, fs, slit=1.0e-3, r_mic=0.4, seed=0, rho=1.18, c=346.0):
    """Turbulent hiss from a slit of width ``slit`` in a flow U: noise shaped
    as a band around f_c = 0.2 U / slit (one octave each side), level as a
    turbulent dipole, p_rms about rho U^3 slit / (c r) x 0.1 (an order of
    magnitude, not a measurement: a 1 mm slit at 30 m/s gives about 60 dB SPL
    at 0.4 m).  The shaping uses the mean U and the level follows U(t)^3."""
    u = np.asarray(u_flow, float)
    n = len(u)
    rng = np.random.default_rng(seed)
    w = rng.standard_normal(n)
    f = np.fft.rfftfreq(n, 1.0 / fs)
    fc = 0.2 * max(np.mean(u), 1.0) / slit
    shape = np.exp(-0.5 * (np.log2(np.maximum(f, 1.0) / fc)) ** 2)
    x = np.fft.irfft(np.fft.rfft(w) * shape, n)
    x /= np.std(x) or 1.0
    return x * 0.1 * rho * u ** 3 * slit / (c * r_mic)


class TwinJet:
    """Two flues into one window (catalogue C2): each with its own exit height,
    cut-up and labium offset, both driven by the same window flow, their
    dipole sources adding; one vortex loss.  Uses JetDrive's equations
    (see jet.py), constant amplification."""

    def __init__(self, flue_a, flue_b, rho, fs, **params):
        from .jet import JetDrive
        self.jets = [JetDrive(flue_a, rho, fs, **params), JetDrive(flue_b, rho, fs, **params)]
        self.fs, self.rho = fs, rho

    def run(self, load, pressure, seed=0, seed_hz=None):
        from .core import solve_quadratic_loss
        fs, rho = self.fs, self.rho
        n = len(pressure)
        dt = 1.0 / fs
        js = self.jets
        sw = js[0].sw                                    # the window: the first flue's cut-up and width
        kl = js[0].k_loss
        consts = []
        for j in js:
            j.seed_hz = seed_hz
            consts.append({"h": j.h, "b": j.b, "H": j.H, "y0": j.y0, "g0": float(j.gain(0.0, 1.0)),
                           "src": rho * j.delta_d / sw * fs, "wfs": j.W * fs / j.p["cp_over_u"],
                           "lw": j.lw, "nz": j._noise(n, seed + 7 * len(consts)).tolist()})
        pressure = np.asarray(pressure, float).tolist()
        q, pl = [0.0] * n, [0.0] * n
        us = [1e-3, 1e-3]
        qin_prev = [None, None]
        for i in range(n):
            ps = 0.0
            for k, cst in enumerate(consts):
                u = us[k] + dt * (pressure[i] - 0.5 * rho * us[k] ** 2) / (rho * cst["lw"])
                u = max(u, 1e-3)
                us[k] = u
                tau = cst["wfs"] / u
                d = int(tau)
                fr = tau - d
                j0 = i - d
                e = cst["nz"][i]
                if j0 >= 1:
                    e += (cst["h"] / u) * cst["g0"] / sw * ((1.0 - fr) * q[j0] + fr * q[j0 - 1])
                qi = cst["b"] * cst["H"] * u * (1.0 + math.tanh((e - cst["y0"]) / cst["b"]))
                if qin_prev[k] is None:
                    qin_prev[k] = qi
                ps += cst["src"] * (qi - qin_prev[k])
                qin_prev[k] = qi
            a, b = load.thevenin()
            qq = solve_quadratic_loss(a, b - ps, kl)
            pp = a * qq + b
            load.commit(qq, pp)
            q[i], pl[i] = qq, pp
        return {"q": np.array(q), "p": np.array(pl)}
