"""junction.py: a bore split at a junction, with nonlinear losses there.

The bore is cut at x_split (mm from the labium):

    mouth --[ waveguide, lossless cylinder 0..x_split ]-- node --[ Reflectance: the rest ]
                                                            |
                                                   optional side branch
                                                   (Reflectance of neck + closed stub)

At the node two nonlinear losses can act, each the quasi-steady separation
loss of a flow through an abrupt change of section, dp = xi rho u|u| / 2:

- in series on the main line (a step, a bulge, an orifice): flow Q toward
  the foot loses xi_plus, flow toward the mouth xi_minus, u = Q / S_bore.
  Unequal coefficients rectify: they make even harmonics (a Tesla channel
  or a one-sided step is the extreme case);
- in the side branch's neck (a stub's or a Helmholtz resonator's
  entrance), u = Q_branch / S_neck, symmetric.

Each sample the node is solved before the mouth: its incoming wave left the
mouth at least one sample earlier (the waveguide is longer than one sample;
at 48 kHz anything over 7.2 mm).  Seen from the mouth the whole thing is
one Element whose Thevenin equivalent is (Zc, 2 b), b the wave arriving
back from the node.

Equations at the node, with a the wave arriving from the mouth and A, B the
Thevenin of the bore beyond (and A_s, B_s of the branch):

    series loss only:   k Q|Q| + (Zc + A) Q + (B - 2a) = 0,    p_node = 2a - Zc Q
    branch neck loss:   R = 1 / (1/Zc + 1/A),  P0 = R (2a/Zc + B/A)
                        k_n Q_s|Q_s| + (A_s + R) Q_s + (B_s - P0) = 0,   p_node = P0 - R Q_s

Both are the quadratic `core.solve_quadratic_loss` solves; for the series
loss k is chosen by the sign the root must have (opposite to the constant).
"""
import math

import numpy as np

from . import bore as bore_mod
from .core import Element, Reflectance, solve_quadratic_loss


class _Delay:
    """A fractional delay line, linear interpolation."""

    def __init__(self, delay_samples, n=256):
        self.d = int(delay_samples)
        self.fr = delay_samples - self.d
        if self.d < 1:
            raise ValueError("a junction waveguide must be at least one sample long")
        self.n = n
        self.reset()

    def reset(self):
        self.buf = [0.0] * self.n
        self.w = 0                  # where the next sample goes

    def read(self):
        """The value written (delay) samples before the next write."""
        i0 = (self.w - self.d) % self.n
        i1 = (self.w - self.d - 1) % self.n
        return (1.0 - self.fr) * self.buf[i0] + self.fr * self.buf[i1]

    def write(self, x):
        self.buf[self.w] = x
        self.w = (self.w + 1) % self.n


def shifted_geometry(geom, x_split_mm, keep_branch=True):
    """The part of a geometry beyond x_split, as a geometry starting there."""
    g = {k: (dict(v) if isinstance(v, dict) else v) for k, v in geom.items()}
    b = dict(geom["bore"])
    b["length_mm"] = b["length_mm"] - x_split_mm
    b["holes"] = [{"x_mm": h["x_mm"] - x_split_mm, "d_mm": h["d_mm"]} for h in b.get("holes", [])]
    if b.get("bulge"):
        b["bulge"] = dict(b["bulge"], x_mm=b["bulge"]["x_mm"] - x_split_mm)
    if b.get("branch"):
        b["branch"] = dict(b["branch"], x_mm=b["branch"]["x_mm"] - x_split_mm) if keep_branch else None
    g["bore"] = b
    return g


def branch_impedance(branch, c, rho):
    """Neck + closed stub as a one-port (the shunt of voice.side_branch,
    without its tiny series term), and the neck's characteristic impedance."""
    import bore1d                                    # on the path via synth.bore
    b = branch["neck_d_mm"] / 2000.0
    t = branch["neck_t_mm"] / 1000.0
    bs = branch["stub_d_mm"] / 2000.0
    ls = branch["stub_len_mm"] / 1000.0

    def z(f):
        w = 2.0 * math.pi * np.asarray(f, float)
        neck = bore1d.cylinder(w, t + 0.6 * b, b, c, rho)
        stub = bore1d.cylinder(w, ls, bs, c, rho)
        A, B, C, D = bore1d.mat_mul(neck, stub)
        return (A * 1e12 + B) / (C * 1e12 + D)
    return z, rho * c / (math.pi * b * b), math.pi * b * b


class SplitBore(Element):
    """The bore of ``geom`` cut at ``x_split_mm``.  ``xi_plus``/``xi_minus``:
    series loss coefficients at the node (flow toward the foot / toward the
    mouth); ``branch_xi``: loss coefficient of the side branch's neck, which
    makes the branch a separate nonlinear module (else it stays in the
    linear bore beyond).  ``branch_element``: any Element (branches.py) as
    the branch at the node instead, with ``branch_area`` its entrance and
    ``branch_xi`` / ``branch_xi_out`` the entrance losses for flow into and
    out of it (unequal: a rectifier).  The geometry's own branch, if any,
    then stays in the linear bore beyond."""

    def __init__(self, geom, fs, x_split_mm, xi_plus=0.0, xi_minus=None, branch_xi=None, refl_length_s=0.04,
                 branch_element=None, branch_area=None, branch_xi_out=None):
        geom = bore_mod.load_geometry(geom)
        full = bore_mod.Bore(geom)
        self.c, self.rho, self.zc, self.area = full.c, full.rho, full.zc, full.area
        separate_branch = branch_element is None and branch_xi is not None and geom["bore"].get("branch")
        beyond = bore_mod.Bore(shifted_geometry(geom, x_split_mm, keep_branch=not separate_branch))
        self.down = Reflectance(beyond.impedance, beyond.zc, fs, length_s=refl_length_s)
        self.branch = None
        self.k_branch = self.k_branch_out = 0.0
        if separate_branch:
            zb, zcb, sn = branch_impedance(geom["bore"]["branch"], self.c, self.rho)
            self.branch = Reflectance(zb, zcb, fs, length_s=refl_length_s)
            self.k_branch = self.k_branch_out = branch_xi * self.rho / (2.0 * sn * sn)
        elif branch_element is not None:
            self.branch = branch_element
            if branch_area and branch_xi:
                self.k_branch = branch_xi * self.rho / (2.0 * branch_area ** 2)
                xo = branch_xi if branch_xi_out is None else branch_xi_out
                self.k_branch_out = xo * self.rho / (2.0 * branch_area ** 2)
        xm = xi_plus if xi_minus is None else xi_minus
        self.k_plus = xi_plus * self.rho / (2.0 * self.area ** 2)
        self.k_minus = xm * self.rho / (2.0 * self.area ** 2)
        self.delay = x_split_mm / 1000.0 / self.c * fs
        self.right = _Delay(self.delay)              # mouth -> node
        self.left = _Delay(self.delay)               # node -> mouth
        self.reset()

    def reset(self):
        self.right.reset()
        self.left.reset()
        self.down.reset()
        if self.branch is not None:
            self.branch.reset()
        self.q_node = 0.0

    def _node(self):
        a = self.right.read()
        zc = self.zc
        ad, bd = self.down.thevenin()
        if self.branch is None:
            c = bd - 2.0 * a
            k = self.k_plus if c < 0.0 else self.k_minus     # the root's sign is opposite to c
            q = solve_quadratic_loss(zc + ad, c, k)
            p = 2.0 * a - zc * q
            self.down.commit(q, ad * q + bd)
        else:
            asb, bsb = self.branch.thevenin()
            r = 1.0 / (1.0 / zc + 1.0 / ad)
            p0 = r * (2.0 * a / zc + bd / ad)
            cc = bsb - p0
            qs = solve_quadratic_loss(asb + r, cc, self.k_branch if cc < 0.0 else self.k_branch_out)
            p = p0 - r * qs
            q = (2.0 * a - p) / zc
            self.down.commit((p - bd) / ad, p)
            self.branch.commit(qs, p)
            if self.k_plus or self.k_minus:
                raise NotImplementedError("series and branch losses at one node")
        self.q_node = q
        self.left.write(p - a)                        # the wave going back to the mouth

    def thevenin(self):
        self._b = self.left.read()                    # read before the node writes this sample's wave
        self._node()
        return self.zc, 2.0 * self._b

    def commit(self, q, p):
        self.right.write(0.5 * (p + self.zc * q))


def section_junction(geom):
    """Where the recorded sections' junction losses go, and the physical
    coefficients (quasi-steady, from the geometry):

    - bulge: split at the bulge's upstream end; in either direction the flow
      meets one 45-degree expansion (13.5 -> 17 mm, Borda (1 - 0.63)^2 = 0.14,
      a 45-degree cone recovers about a fifth of it) and one contraction
      (about 0.03): xi about 0.15 each way, symmetric;
    - stub: split at the neck's axis; the 4 mm, 2 mm long sharp-edged neck,
      entrance about 0.5 plus exit about 1.0: xi about 1.5 each way;
    - straight: split at the same place, no loss (the control)."""
    b = geom["bore"]
    if b.get("bulge"):
        bl = b["bulge"]
        return {"x_split_mm": bl["x_mm"] - bl["cyl_len_mm"] / 2 - bl["cone_mm"], "xi_plus": 0.15, "xi_minus": 0.15}
    if b.get("branch"):
        return {"x_split_mm": b["branch"]["x_mm"], "branch_xi": 1.5}
    return {"x_split_mm": 34.0, "xi_plus": 0.0}
