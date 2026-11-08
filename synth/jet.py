"""jet.py: the flue jet on a labium, the jet-drive model, as a nonlinear source
that solves against a Thevenin load each sample.

The model (Verge et al. 1997; Fabre, Hirschberg, Wijnands 1996; Auvray,
Fabre, Lagree 2012; review: Fabre, Gilbert, Hirschberg, Pelorson 2012):

  jet speed     rho l_w dU/dt = P - rho U^2 / 2           (windway inertia, Bernoulli)
  receptivity   eta(t) = (h / U) G v(t - tau),  v = Q / S_w,  tau = W / c_p
  flow split    Q_in = b H U (1 + tanh((eta - y0) / b))    (Bickley profile)
  source        p_src = +(rho delta_d / S_w) dQ_in/dt,     delta_d = (4/pi) sqrt(2 h W)
  vortex loss   p_los = -(rho / 2) (Q / (alpha_v S_w))^2 sgn Q
  loop          p_src + p_los = p_load(Q) = A Q + B        (the mouth and bore)

Q, v and eta are all positive into the pipe; p_src is the pressure the jet's
injection adds on the pipe side, which drives Q into the pipe.  (Fabre et
al. write the source with a minus sign because their acoustic velocity is
counted outward.)  With this sign the first register sits near a Strouhal
number f W / U of 0.1, as real recorders do; the opposite sign would put it
near 0.34, a blowing pressure of 30 Pa for our D5.

h windway exit height, H its width, W the cut-up, S_w = W H the window,
b = (b/h) h the jet half-width, c_p = (c_p/U) U the convection speed, y0 the
offset of the jet's centre line outside the labium.  G = exp(alpha_i W) is
the jet's spatial amplification.  ``gain_model="constant"`` (the literature's
choice) takes alpha_i = (alpha_i h) / h; ``"bickley"`` makes it depend on
frequency as the sinuous mode of a Bickley jet roughly does,
alpha_i b = kappa s (1 - s/s_c) with s = omega b / U, applied as a
zero-phase filter (it favours the upper modes strongly; kept as an option).
Turbulent breath noise is a low-passed random displacement added to eta.
"""
import math

import numpy as np

from .core import Inertance, Parallel, Reflectance, Resistance, Series, solve_quadratic_loss

DEFAULTS = {
    "b_over_h": 0.4,        # Bickley half-width at the labium / windway exit height
    "cp_over_u": 0.45,      # convection speed of the jet's disturbances / jet speed
    "gain_model": "constant",
    "alpha_h": 0.4,         # constant model: alpha_i h
    "kappa": 0.8,           # bickley model: alpha_i b = kappa s (1 - s/s_c)
    "s_c": 1.0,
    "s_lp": 0.5,            # lowpass model: G = G0 / (1 + (s / s_lp)^2), s = omega b / U
    "alpha_v": 0.6,         # vena contracta of the flow separating at the labium
    "y0_m": None,           # labium offset; None = from the geometry
    "noise": 0.0,           # rms turbulent jet displacement / b
    "noise_fc_hz": 4000.0,  # its low-pass corner
    "fir_half": 12,         # bickley and lowpass models: half-length of the amplification filter
    "source_sign": 1.0,
}


class JetDrive:
    def __init__(self, flue, rho, fs, **params):
        p = dict(DEFAULTS)
        unknown = set(params) - set(p)
        if unknown:
            raise TypeError(f"unknown jet parameters {sorted(unknown)}")
        p.update(params)
        self.p = p
        self.rho = rho
        self.fs = fs
        self.h = flue["h"]
        self.H = flue["width"]
        self.W = flue["W"]
        self.lw = flue["windway_len"]
        self.y0 = flue["y0"] if p["y0_m"] is None else p["y0_m"]
        self.b = p["b_over_h"] * self.h
        self.sw = self.W * self.H
        self.delta_d = 4.0 / math.pi * math.sqrt(2.0 * self.h * self.W)
        self.k_loss = rho / (2.0 * (p["alpha_v"] * self.sw) ** 2)
        self._nf = 512
        self._ff = np.fft.rfftfreq(self._nf, 1.0 / fs)

    def gain(self, f, u):
        """G = exp(alpha_i W) at frequency f for jet speed u."""
        f = np.asarray(f, float)
        g0 = math.exp(self.p["alpha_h"] * self.W / self.h)
        if self.p["gain_model"] == "constant":
            return np.full(f.shape, g0)
        s = 2.0 * math.pi * f * self.b / u
        if self.p["gain_model"] == "lowpass":
            return g0 / (1.0 + (s / self.p["s_lp"]) ** 2)
        ab = np.clip(self.p["kappa"] * s * (1.0 - s / self.p["s_c"]), 0.0, None)
        return np.exp(ab * self.W / self.b)

    def _fir(self, u, half):
        if self.p["gain_model"] == "constant" or half == 0:
            return np.array([float(self.gain(0.0, u))])
        g = np.fft.irfft(self.gain(self._ff, u), self._nf)
        k = np.arange(-half, half + 1)
        w = 0.5 * (1.0 + np.cos(math.pi * k / (half + 1)))
        fir = g[k % self._nf] * w
        return fir * (float(self.gain(0.0, u)) / np.sum(fir))      # keep the DC gain exact

    def _noise(self, n, seed):
        """Breath noise: white noise through a one-pole low-pass (applied in the
        frequency domain), unit rms, times noise * b; plus a tiny seed so a
        silent start can grow."""
        p = self.p
        rng = np.random.default_rng(seed)
        white = rng.standard_normal(n)
        nz = np.zeros(n)
        if p["noise"] > 0:
            a_n = math.exp(-2.0 * math.pi * p["noise_fc_hz"] / self.fs)
            w = 2.0 * math.pi * np.fft.rfftfreq(n)
            shaped = np.fft.irfft(np.fft.rfft(white) / (1.0 - a_n * np.exp(-1j * w)), n)
            nz = shaped / (np.std(shaped) or 1.0) * p["noise"] * self.b
        nz = nz + 1e-6 * self.b * rng.standard_normal(n)
        if self.seed_hz:
            # a 10 ms nudge of the jet at the wanted regime's frequency: the
            # model's stand-in for the player's attack choosing a regime
            m = min(n, int(0.01 * self.fs))
            t = np.arange(m) / self.fs
            nz[:m] += 0.05 * self.b * np.sin(2.0 * math.pi * self.seed_hz * t) * np.sin(math.pi * t / t[-1])
        return nz

    seed_hz = None

    def run(self, load, pressure, seed=0, seed_hz=None, supply=None):
        """Step the jet against ``load`` for len(pressure) samples.  Uses the
        fused kernel when the load is Series(Parallel(Inertance, Resistance),
        Reflectance), the generic Element interface otherwise.  ``seed_hz``
        nudges the jet at that frequency for the first 10 ms, to pick a regime
        where several are stable.  ``supply``: a callable returning an extra
        pressure (Pa) added to the blowing pressure each sample, read before
        the sample is solved (a feedback tube into the windway); it forces the
        generic kernel.  Returns a dict of arrays: q (flow into the pipe),
        p (load pressure), qin, eta, u."""
        self.seed_hz = seed_hz
        if fused_layout(load) and supply is None:
            return self._run_fused(load, pressure, seed)
        return self._run(load, pressure, seed, supply)

    # The two kernels below are the same model; test_synth checks they agree.

    def _run(self, load, pressure, seed, supply=None):
        p = self.p
        fs, rho = self.fs, self.rho
        n = len(pressure)
        h, b, y0, H = self.h, self.b, self.y0, self.H
        src = p["source_sign"] * rho * self.delta_d / self.sw * fs
        kl, cp, lw, dt = self.k_loss, p["cp_over_u"], self.lw, 1.0 / fs
        nz = self._noise(n, seed)
        q, pl, qin, eta, ua = (np.zeros(n) for _ in range(5))
        u, qin_prev = 1e-3, None
        fir, half, u_fir = None, 0, -1.0
        for i in range(n):
            pp = pressure[i] + (supply() if supply is not None else 0.0)
            u += dt * (pp - 0.5 * rho * u * u) / (rho * lw)
            u = max(u, 1e-3)
            ua[i] = u
            tau_s = self.W / (cp * u) * fs
            if fir is None or abs(u - u_fir) > 0.01 * u_fir:
                half = max(0, min(p["fir_half"], int(tau_s) - 2)) if p["gain_model"] != "constant" else 0
                fir = self._fir(u, half) / self.sw
                u_fir = u
            d = int(tau_s)
            fr = tau_s - d
            j0 = i - d
            if j0 - 1 - half >= 0:
                v0 = float(np.dot(fir, q[j0 - half:j0 + half + 1]))
                v1 = float(np.dot(fir, q[j0 - 1 - half:j0 + half]))
                e = (h / u) * ((1.0 - fr) * v0 + fr * v1)
            else:
                e = 0.0
            e += nz[i]
            qi = b * H * u * (1.0 + math.tanh((e - y0) / b))
            if qin_prev is None:
                qin_prev = qi
            ps = src * (qi - qin_prev)
            qin_prev = qi
            a_l, b_l = load.thevenin()
            qq = solve_quadratic_loss(a_l, b_l - ps, kl)
            pload = a_l * qq + b_l
            load.commit(qq, pload)
            q[i], pl[i], qin[i], eta[i] = qq, pload, qi, e
        return {"q": q, "p": pl, "qin": qin, "eta": eta, "u": ua}

    def _run_fused(self, load, pressure, seed):
        p = self.p
        use_fir = p["gain_model"] != "constant"
        qa = np.zeros(len(pressure)) if use_fir else None
        fir, half, u_fir = None, 0, -1.0
        mouth, refl = load.elements
        ind, res = mouth.elements
        fs, rho = self.fs, self.rho
        n = len(pressure)
        h, b, y0, H = self.h, self.b, self.y0, self.H
        src = p["source_sign"] * rho * self.delta_d / self.sw * fs
        kl, cp, lw, dt = self.k_loss, p["cp_over_u"], self.lw, 1.0 / fs
        g0 = float(self.gain(0.0, 1.0)) / self.sw
        w_fs = self.W * fs / cp
        nz = self._noise(n, seed).tolist()
        pressure = np.asarray(pressure, float).tolist()
        q, pl, qin, eta, ua = ([0.0] * n for _ in range(5))
        # mouth: parallel R-L, refl: reflection function, inlined
        aL, R = float(ind.a), float(res.r)
        aM = 1.0 / (1.0 / aL + 1.0 / R)
        q1L, p1L = ind.q1, ind.p1
        zc, r0 = float(refl.zc), float(refl.r0)
        aR = zc * (1.0 + r0) / (1.0 - r0)
        bR_k = 2.0 / (1.0 - r0)
        rrev, buf, K = refl._rrev, refl.buf, refl.k
        pos = refl.pos
        a_tot = aM + aR
        u, qin_prev = 1e-3, None
        tanh, sqrt, dot = math.tanh, math.sqrt, np.dot
        k4 = 4.0 * kl
        for i in range(n):
            u += dt * (pressure[i] - 0.5 * rho * u * u) / (rho * lw)
            if u < 1e-3:
                u = 1e-3
            ua[i] = u
            tau_s = w_fs / u
            d = int(tau_s)
            fr = tau_s - d
            j0 = i - d
            if use_fir:
                if fir is None or abs(u - u_fir) > 0.01 * u_fir:
                    half = max(0, min(p["fir_half"], d - 2))
                    fir = self._fir(u, half) / self.sw
                    u_fir = u
                if j0 - 1 - half >= 0:
                    v0 = float(dot(fir, qa[j0 - half:j0 + half + 1]))
                    v1 = float(dot(fir, qa[j0 - 1 - half:j0 + half]))
                    e = (h / u) * ((1.0 - fr) * v0 + fr * v1) + nz[i]
                else:
                    e = nz[i]
            elif j0 >= 1:
                e = (h / u) * g0 * ((1.0 - fr) * q[j0] + fr * q[j0 - 1]) + nz[i]
            else:
                e = nz[i]
            qi = b * H * u * (1.0 + tanh((e - y0) / b))
            if qin_prev is None:
                qin_prev = qi
            ps = src * (qi - qin_prev)
            qin_prev = qi
            # Thevenin of the load
            bL = -aL * q1L - p1L
            bM = aM * (bL / aL)
            hist = float(dot(rrev, buf[pos + 1:pos + K]))
            bR = bR_k * hist
            c = bM + bR - ps
            qq = -2.0 * c / (a_tot + sqrt(a_tot * a_tot + k4 * abs(c)))
            pm = aM * qq + bM
            pr = aR * qq + bR
            q1L = (pm - bL) / aL
            p1L = pm
            pp = 0.5 * (pr + zc * qq)
            buf[pos] = pp
            buf[pos + K] = pp
            pos += 1
            if pos == K:
                pos = 0
            q[i], pl[i], qin[i], eta[i] = qq, pm + pr, qi, e
            if use_fir:
                qa[i] = qq
        ind.q1, ind.p1 = q1L, p1L
        refl.pos = pos
        return {k: np.array(v) for k, v in (("q", q), ("p", pl), ("qin", qin), ("eta", eta), ("u", ua))}


def fused_layout(load):
    return (isinstance(load, Series) and len(load.elements) == 2
            and isinstance(load.elements[0], Parallel) and isinstance(load.elements[1], Reflectance)
            and len(load.elements[0].elements) == 2
            and isinstance(load.elements[0].elements[0], Inertance)
            and isinstance(load.elements[0].elements[1], Resistance))
