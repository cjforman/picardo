# Catalogue of printable sound mechanisms

Research note for the picardo simulator (brief v2, step 1). 2026-10-31.

Each entry: the physics that models it, what sets its frequency and level,
whether our printer can make it (E3D ToolChanger, PLA, 0.4 mm nozzle,
0.2 mm layers, single-line bridges good, TPU possible but not set up), the
synth module that will carry it, and a confidence grade:

- **M, measured here**: we have printed it and recorded it.
- **S, standard physics**: textbook or well-replicated literature, never
  printed here; the model is trusted in kind, its constants are not.
- **X, speculative**: the physics is plausible but either the mechanism
  has not been demonstrated in this form or its strength is unknown to an
  order of magnitude.

Numbers below assume blowing pressure P = 300 to 1000 Pa (a recorder's soft
to loud), so a flue jet speed U = sqrt(2P/rho) = 22 to 41 m/s; air
rho = 1.18 kg/m^3, c = 346 m/s, nu = 1.55e-5 m^2/s; PLA E = 3.5 GPa,
rho = 1240 kg/m^3, loss factor 0.01 to 0.03.

**Design principle (the owner, 2026-11-01).** Materials are not limited to
PLA and TPU: other simple materials and added components are allowed when
they exploit acoustic physics (a film membrane, a cane or metal reed, a
metal tongue), but no electronics. The preference is a clever design in
**one material** plus the **skill of the player**: an AI-designed instrument
that a human musician has to learn to master. So the ranking for the
picardo is (1) one-material printed geometry, (2) player levers (breath,
attack, fingers, half-holing, thumb ports, slides), (3) a second simple
material only where it buys a mechanism nothing printable can (the dizi
film, a free-reed tongue in brass or spring steel instead of PLA, which
would remove the damping and fatigue problems of A7). Steps 4 and 5 report,
for every target, how much is geometry and how much is the player.

Short version, the push-backs first:

- A Tesla valve does nothing useful at acoustic amplitudes (entry F3). In
  the windway it is a breath-noise generator and a pressure loss, not an
  even-harmonic generator (F4).
- Printed strands will not lock in to their bending modes in air (A4): PLA
  is a thousand times denser than air and damps too much. A strand chord is
  a set of breath-controlled Aeolian glissandi, weak (about 20 dB below the
  whistle), not an Aeolian harp.
- Strands as sympathetic resonators inside the bore do nothing measurable
  (B6). Plates in the bore wall do (B7), but they are a notch like the Stub,
  not a new kind of voice, unless they are slack enough to buzz (a dizi
  membrane, B8).
- There is no acoustic ring modulator (C1). Two oscillators through a
  nonlinearity give intermodulation with both carriers present, and
  usually lock to each other.
- Two jets on one bore lock to the same mode (A1 and C2). Two independent
  voices need a self-pitched source (free reed, membrane, the player's own
  lips) or a second bore.

---

## A. Sources

### A1. Flue jet on a labium (what we have) — M

**Physics.** Jet-drive model (Coltman; Verge, Fabre, Hirschberg et al.
1997; Fabre, Gilbert, Hirschberg, Pelorson 2012, *Annu. Rev. Fluid Mech.*;
Auvray, Fabre, Lagrée 2012): the acoustic velocity through the window
deflects the jet at the flue exit; the deflection grows and convects to the
labium at c_p of 0.4 to 0.6 U, so it arrives delayed by tau = W/c_p
(W the cut-up); the jet's flow divides between inside and outside the
labium as a hyperbolic tangent of its displacement; the fluctuating
injection is a dipole pressure source across the window; vortex shedding
at the labium is a quadratic loss that sets the amplitude. Equations in
`notes/synth.md`.

**Frequency.** A bore resonance (minimum of |Z_mouth + Z_bore|), pulled
slightly by the jet; which resonance is set by the jet's Strouhal number
f W / U (about 0.1 for the first hydrodynamic mode), so breath selects the
register.

**Level and timbre.** The tanh nonlinearity: a jet centred on the labium
gives odd harmonics, an offset gives even ones; the bore's peaks shape the
rest; vortex loss limits the level. Breath noise from jet turbulence.

**Realisability.** Printed and playing (head v2, v3). Needs a laminar jet:
windway 1.0 mm at the exit, smooth walls, sharp labium.

**Module.** `synth.jet.JetDrive` (step 2), validated against the
Straight, Stub and Bulge recordings.

### A2. Single reed on a mouthpiece — S

**Physics.** Pressure-controlled valve closing against the lay, inward
striking in Fletcher's classification (closes with mouth pressure, opens
with bore pressure): quasi-static flow Q = w H (1 - Δp/p_M) sqrt(2Δp/rho)
(Wilson and Beavers 1974; Dalmont, Gilbert, Ollivier 2003), reed as a
damped mass-spring well above the playing frequency. Plays near the MAXIMA
of the bore impedance; on our cylinder, a clarinet: an octave below the
whistle, weak even harmonics, overblows a twelfth (`sim/reed.py`).

**Frequency.** Bore impedance maxima; the reed resonance (cane: 2 to
3 kHz) pulls it down a little. **Level** rises steeply above the threshold
pressure (about a third of p_M, the closing pressure); timbre brightens with
pressure as the reed starts to beat.

**Realisability.** `reed_head` is printed (with the set). Not played yet: the
reed trials were postponed. Cane or synthetic reeds, not printed ones.
Printed PLA reeds are X (stiff, lossy, fatigue).

**Module.** `PressureValve(kind="inward")`, step 3.

### A3. Pressure-controlled lips — S (player's lips), X (printed lips)

**Physics.** The same valve model with other signs (Fletcher 1993, *JASA*
93:2172): outward striking (+,-), opened by mouth pressure, as brass lips;
sideways (+,+), opened by both, as the larynx and the songbird labia. An
outward or sideways valve sounds just above its own resonance and can
oscillate without a resonator; on a strong bore it locks to a peak. Lip
and vocal-fold models with one or two masses are standard (Adachi and Sato
1996; Ishizaka and Flanagan 1972).

**Frequency.** Lip resonance (tension times mass) on a weak resonator;
nearest bore impedance maximum on a strong one. **Level**: high; lips are
the loudest source in this list.

**Realisability.**
- **The player's own lips on a printed cup mouthpiece** (S, an hour's
  print): our 13.5 mm bore is near a trumpet leadpipe (11.7 mm). Buzzed
  into the body with a cup mouthpiece, the instrument becomes a small bugle:
  closed-open cylinder resonances, roughly odd multiples of c/4L. The most
  certain non-jet source we can build.
- **Printed lips** (X): two TPU lips 0.3 to 0.6 mm thick held in tension by
  a printed frame. TPU 95A has E of about 25 to 30 MPa; a lip 8 mm long and
  0.4 mm thick under a few newtons of tension resonates in the low hundreds
  of hertz. Artificial lips in brass research are water-filled latex
  (Cullen, Gilbert, Campbell 2000); dry printed TPU will be stiffer and
  noisier. Needs TPU set up.

**Module.** `PressureValve(kind="outward"|"sideways")`, one-mass lip, step 3.

### A4. Aeolian tones from printed strands — S (the tone), X (lock-in)

**Physics.** Vortex shedding behind a cylinder of diameter d in a flow U at
f = St U / d with St about 0.2 (Re = U d / nu from about 50 to 1e5). The
fluctuating lift is a dipole: p_rms = omega F' cos(theta) / (4 pi c r), with
F' = 0.5 rho U^2 d l_c C_L', C_L' of 0.3 to 0.6, correlation length l_c of
a few d.

**Frequency.** Set by U / d, so it slides with breath: a 1 mm strand in a
26 m/s jet sheds at 5.2 kHz, 2 mm at 2.6 kHz, 3 mm at 1.7 kHz; 0.4 mm (one
extrusion line) at 13 kHz. Pitch goes as sqrt(P): a factor of 2 in breath
pressure is a tritone.

**Level.** For d = 1 mm, 10 mm of span in a 26 m/s jet, C_L' = 0.5: about
0.04 Pa at 0.4 m, 66 dB SPL, against roughly 85 dB for the recorder at the
same distance. About 20 dB down: audible as an edge on the sound, not a
voice.

**Lock-in (the Aeolian harp) is the speculative part, and probably fails.**
A harp string locks the shedding to one of its own modes because it is
light for its stiffness and barely damped. The parameter that decides it is
the mass-damping (Scruton) number Sc = 2 m* zeta with m* the solid-to-fluid
density ratio. PLA in air: m* about 1000, zeta 0.005 to 0.015, so Sc of
order 10 to 30, where vortex-induced vibration amplitudes are below 1 % of
the diameter (Griffin plot). The strand will not move enough to take
control of the shedding. A strand chord is therefore a set of
breath-pitched Aeolian tones, not a tuned chord. A clamped-clamped PLA
strand 0.4 mm thick and 16 mm long has its first bending mode near 2.3 kHz,
so tuning the strand to the shedding is printable; it just will not matter
much.

**Where it goes.** Not in the jet that drives the labium: a strand there
disturbs the jet and the note fails. It needs its own air path (a second
flue or a slot fed from the windway's inlet chamber), or the exhaust above
the labium, where the flow is weaker and turbulent.

**Module.** `AeolianSource` (Strouhal oscillator, weak lock-in term with
Sc), step 3. The measured lock-in, if any, would come from print 1 of the
shortlist.

### A5. Edge tone without a resonator — S

**Physics.** The same jet instability with the feedback through the
hydrodynamic near field of the edge instead of a resonator (Powell 1961;
Crighton 1992). Brown's empirical law (1937): f = 0.466 j (U - 40)(1/h - 0.07)
in cgs units (U in cm/s, h the flue-to-edge distance in cm), j = 1, 2.3,
3.8, 5.4 for the successive stages.

**Frequency.** For U = 26 m/s and h = 5.5 mm, stage 1 is about 2.1 kHz;
pitch rises with breath and jumps between stages with hysteresis.
**Level.** Weak (a dipole at the edge), and unstable in pitch.

**Realisability.** Trivial: the head without a body is close to it (the head
alone sounds at 1.36 kHz because its short bore still acts as a resonator).
Useful as a breath-swept whistle or noise colour, not as a voice.

**Module.** `JetDrive` with a near-field feedback load instead of a bore.

### A6. Helmholtz whistle (ocarina, referee whistle) — S

**Physics.** A jet driving a cavity of volume V through an opening; the
cavity is a Helmholtz resonator, f = (c / 2 pi) sqrt(A / (V L')), with A
the total open area of the window and any holes and L' their effective
neck length. Finger holes add area, so pitch rises with the number of
holes open, independent of where they are.

**Frequency.** 1 cm^3 with a 5 by 10 mm window of 3 mm effective neck:
about 7 kHz; 20 cm^3: about 1.6 kHz. **Level**: high, nearly sinusoidal
(no harmonic resonances), with breath noise.

**Realisability.** Easy to print. This is also the failure mode of a
series cavity behind the window (`PLAN.md` 1.3): the jet locks to the
Helmholtz mode instead of the bore.

**Module.** `JetDrive` on a lumped `Helmholtz` load (step 3).

### A7. Free reed — S (physics), X (printed)

**Physics.** A tongue swinging through a closely fitting slot, as in
harmonicas, accordions, the sheng: self-pitched, sounding at its own
cantilever frequency nearly regardless of the pipe (St Hilaire, Wilson,
Beavers 1971; Millot and Baumann 2007; Cottingham). The pipe, if tuned to
the reed, adds level and changes the timbre (sheng, khaen).

**Frequency.** f1 = 0.162 (t / L^2) sqrt(E / rho), about 270 t/L^2 (SI)
for PLA: 0.6 mm by 20 mm is about 400 Hz, by 14 mm about 830 Hz.
**Level**: moderate; rich spectrum (the slot opens and closes abruptly).

**Realisability.** Tongue and slot print in one piece, the tongue as a
vertical wall so its thickness is set by line width (0.4, 0.8 mm). The
clearance (0.05 to 0.1 mm in metal reeds) is the hard part; a 0.2 mm
clearance leaks and needs more breath. PLA damping (loss factor 0.01 to
0.03 against 1e-4 for brass) makes it breathy; fatigue limits life.

**Module.** `FreeReed` (driven oscillator with flow through the slot as a
function of tongue position), step 3. The lyrebird note explains why this
is the most interesting new source: it is the only printable self-pitched
one.

### A8. Noise port — S

**Physics.** Turbulent flow through a slit or past an edge: broadband
noise, roughly f^-1 to f^-2 above a peak near 0.2 U / (slit width).
Shaped by whatever it feeds.

**Realisability.** Trivial. Useful for breathy targets (the human vowel
has some; a chainsaw has lots).

**Module.** `NoiseSource` with a spectral shape set by U and slit width.

---

## B. Resonators

### B1. Cylindrical bore with tone holes — M

`sim/bore1d.py`: lossy plane-wave segments (Keefe), Keefe/Nederveen tone
holes, unflanged radiation. Calibrated to the printed body (mouth end
correction 27 mm, holes play 1.1 mm smaller than drawn), scale within
13 cents rms. In the synth: reflection function of the frequency-domain
impedance (`synth.waveport.Reflectance`).

### B2. Conical and flared bores — S

Same model with conical segments (spherical-wave transfer matrices) or
stepped cylinders. A cone has a complete harmonic series like an open
cylinder but drives as a closed one under a reed (oboe, saxophone); a flare
raises the upper resonances (brass). Printable as long as overhangs stay
under 45 degrees, so cones are printed upright.

### B3. Closed side branch (the Stub) — M

Quarter-wave notch at f = c / 4L', measured: harmonic 3 of D5 about 20 dB
below the Bulge, and the overblown mode changed from the twelfth to the
octave (`notes/voice_sections.md`). In `sim/voice.py`.

### B4. Local widening (the Bulge) — M

A compact lump of volume detunes the modes relative to each other
(Rayleigh); measured: harmonic 3 of D5 about 11 dB stronger than on the
Straight. In `sim/voice.py`.

### B5. Helmholtz side branch, vents, register holes, lattice cut-off — S

Helmholtz branch: a sharper, lower notch for its size than a stub. Vents
and register holes: an open small hole near a pressure antinode of mode 1
kills mode 1 and favours the octave (the recorder thumb hole). Tone-hole
lattice cut-off (Benade): a row of open holes is a high-pass leak, above
which harmonics no longer stand in the bore, the most important broadband
timbre lever (the dark voice of `PLAN.md` 1.4). All in the 1D model's
reach.

### B6. Printed strands as sympathetic resonators in the bore — X, and push back

A strand in the bore is driven by the acoustic velocity through drag and
added mass. Its density is about 1000 times the air's, so its velocity is
about 1/1000 of the air's even at its own resonance with Q of 30 to 100,
and the energy it takes from or returns to the air column is negligible.
Unless a strand forms part of the wall (B7), it is decorative. Not worth a
module beyond a test that shows this.

### B7. Plates and membranes as part of the bore wall — S

A thin panel in the wall, facing the bore over an opening, is a resonant
side branch: its acoustic impedance is m_a (j omega) + k_a / (j omega) +
r_a with m_a = (modal mass) / A^2. A clamped PLA disc 0.4 mm thick and
20 mm across resonates near 3.4 kHz (30 mm: 1.5 kHz); its acoustic mass
over the opening is of order 500 kg/m^4, and with Q about 30 its resistance
at resonance is about 0.1 to 0.2 of the bore's characteristic impedance, a
notch comparable to the Stub's. So a plate is a printable notch with a
higher Q and a pitch set by thickness and span rather than by length, and
it moves with temperature and clamping. It is not a new kind of voice.

### B8. Slack membrane over a side hole (dizi membrane, mirliton, kazoo) — S in kind, X in model

The Chinese dizi's *dimo*, a very thin membrane over a hole between the
mouth hole and the finger holes, buzzes because it is slack and wrinkled:
a strongly nonlinear, amplitude-dependent shunt that adds bright,
rattling upper partials. Well known in practice; quantitative models are
few. Printed PLA cannot be thin or slack enough; a film (cling film,
cigarette paper, the traditional reed membrane) clamped by a printed ring
can. A one-evening print with a high chance of an audible effect.

**Module.** `MembranePort` with a cubic or impact (buzz) nonlinearity, step 3.

### B9. Coupled chambers — S

Two Helmholtz cavities joined by a neck: two resonances that split as the
coupling grows; as side branches, a double notch or a notch-peak pair
(a formant pair, vowel-like). Lumped model.

---

## C. Nonlinear couplers ("the ring modulator")

### C1. What an acoustic coupler can and cannot do — push back

A ring modulator multiplies two signals and suppresses both carriers. No
air-flow mechanism multiplies cleanly. A flow nonlinearity, Bernoulli's
Q ~ A sqrt(Δp) or the jet's tanh, expanded to second order gives
f1 + f2 and f1 - f2 sidebands with both carriers still present and usually
stronger (intermodulation). And two self-sustained oscillators coupled
through any nonlinearity tend to lock: if f2 / f1 is near a ratio of small
integers they pull to it and the spectrum becomes harmonic (Arnold
tongues); only outside the tongues do they stay quasi-periodic and give
the inharmonic sum-and-difference spectrum (woodwind multiphonics: Backus
1978; Keefe and Laden 1991). So: expect intermodulation, beating and
locking; a pure ring-mod voice is not available.

### C2. Two jets on one labium, or two flues into one bore — X

Both jets are slaved to the bore, so with similar cut-ups they lock to the
same mode and simply add (a louder, slightly breathier note). With
different cut-ups (different tau) one jet prefers mode 1 and the other
mode 2; at an intermediate pressure both modes can be sustained together,
a jet multiphonic, as seen in organ pipes and recorders overblown at the
regime boundary. Model: two `JetDrive` sources on the same window load.
Most of the time the stronger regime wins.

### C3. A reed whose opening a second resonator drives — S

The upstream (mouth or chamber) resonance acts on the reed in series with
the bore: the reed responds to the pressure difference, so a strong
upstream impedance peak can take over or bend the note. Measured in
players: saxophone altissimo and clarinet glissandi are made by tuning the
vocal tract (Chen, Smith, Wolfe 2008, *Science*; Scavone, Lefebvre, da
Silva 2008, *JASA*). A printed chamber behind the reed, with a port the
thumb covers, is a fixed or switchable "vocal tract". In the synth: a
second `Reflectance` on the upstream side of `PressureValve`.

### C4. A flap valve driven by two cavities — X

A printed flap between two resonant cavities responds to their pressure
difference; with both cavities oscillating at their own frequencies and the
flap gating a flow, the flow carries f1, f2 and their intermodulation. A
mechanical intermodulator, but weak unless the flap is light; PLA flaps are
heavy and damped. TPU helps.

### C5. Woodwind multiphonics — S

One reed, a bore with two strong non-harmonic resonances (cross-fingering,
a vent): the reed's nonlinearity drives both and their heterodynes
m f1 + n f2. The best-documented acoustic "coupler", and reachable with a
reed head on a body with a register vent or a branch that splits a mode.

---

## D. Feedback paths

### D1. Tube from a bore port to the windway — S (model), X (strength)

Two effects, and the first is probably the bigger:

1. **The tube is a side branch.** Seen from the bore, a tube ending in the
   windway is nearly closed (the windway is a narrow, high-impedance
   channel), so it notches the bore at its quarter-wave frequencies like a
   Stub, and detunes neighbouring modes.
2. **Jet-speed modulation.** The bore pressure p' arriving in the windway
   adds to the blowing pressure, so the jet speed is modulated:
   U = sqrt(2 (P + g p'(t - t_d)) / rho), with g the fraction reaching the
   flue exit and t_d the tube's delay. A modulated jet speed modulates the
   convective delay and the injected flow, an amplitude and phase
   modulation of the drive at the note frequency, so harmonics and, with a
   long tube, sidebands. With P = 400 Pa and p' = 200 Pa at the port,
   δU / U = g p' / 2P is up to 25 %, a strong effect if g is not small. g
   is the unknown: it depends on where the tube enters the windway and on
   the windway's own acoustics.

**Module.** Waveguide two-port from the bore port to a pressure tap on the
`JetDrive`'s supply (step 3). Print 3 of the shortlist measures it.

### D2. Tube from a bore port to the chamber behind a reed — S

The upstream-resonator case (C3) with a delay: a printed vocal tract fed
from the bore. Standard physics; worth simulating once the reed is
validated.

### D3. A Tesla valve in a feedback path — push back: no effect at acoustic amplitudes

A Tesla valve rectifies because steady flow separates at its junctions and
is steered round a loop in one direction and not the other. That needs the
fluid to travel at least a loop's length (several millimetres) in one
direction before it turns round. The parameter is the stroke length
xi = u / omega against the loop size L (a Keulegan-Carpenter number).
In a feedback tube the acoustic velocity is u = p' / (rho c), about 0.5 to
2.5 m/s for port pressures of 200 to 1000 Pa, so at 600 Hz xi is 0.13 to
0.66 mm, against loops of 5 to 10 mm in the TeslaValve designs: the air
sloshes a few percent of a loop and goes back. The flow never leaves the
junction region and the valve is a symmetric, slightly lossy channel.

Even in steady flow the gain is small: `D:\Source\TeslaValve` found
(2D lattice Boltzmann, not flow-measured; the printed valves have not been
flow-tested) a time-mean valve diodicity of 1.25 for the baseline at
Re 400 and 1.14 for the optimised r2-0004, 1.01 to 1.02 at Re 200.
The asymmetric part of a quadratic loss is (Di - 1)/(Di + 1) of it, about
0.1 at best, and the quadratic loss at u = 2.5 m/s is about
rho u^2 = 7 Pa against an acoustic pressure of 1000 Pa: the even-harmonic
term it could make is some 60 dB below the note. The valve would mainly
add the side-branch effect of its own channel length and some loss.

### D4. A Tesla valve in the windway — push back: it is a noise source

The windway carries steady flow at Re = U h / nu of about 1500 to 2700
(h = 1 mm, U = 22 to 41 m/s), where the TeslaValve simulations and
Nguyen et al. (2021, *Nat. Commun.*: Di of about 2 for Re 300 to 1500 with
Tesla's own planform) say a valve can rectify. But the windway's flow is
DC: the valve only adds a pressure drop (blow harder for the same jet) and
the oscillating part of the windway flow, which is what an asymmetric
element would distort, is small. And the separated, recirculating flow it
relies on trips the jet turbulent: the jet leaves the flue thicker and
noisier, its instability gain drops, and the tone gets breathy or fails.
The even harmonics of a recorder come from the jet's offset from the
labium (A1), a far stronger and simpler lever: move the labium 0.2 mm.
As a deliberate noise port (A8) in a second air path, a Tesla channel
would work as well as any rough slot. Print 2 of the shortlist could
settle it in an evening, but my expectation is "breathier, no new
harmonics".

---

## E. Player levers

Anything a finger or the breath can change while playing, with how fast.

| lever | what it moves | speed | grade |
|---|---|---|---|
| breath pressure | jet register and brightness (A1); reed/lip level and brightness; Aeolian and edge-tone pitch (A4, A5) | 20 to 50 ms | M (A1), S |
| tonguing | articulation; gating a second air path | 20 ms | S |
| finger holes, half-holing | pitch; the lattice cut-off | 30 ms | M |
| thumb on a vent or register hole | register | 30 ms | S |
| thumb on a side port (stub, Helmholtz neck, feedback tube) | switches a notch or a feedback path in and out | 30 ms | S |
| slide on a stub length | moves a notch: a formant the player sweeps (wah) | 100 ms | S |
| sleeve over a Helmholtz neck slot | moves a notch, smaller and quicker than a slide | 50 ms | S |
| bell aperture (iris or finger at the foot) | the beak: radiation and the lowest mode's end correction | 50 ms | S |
| membrane tension lever | pitch of a membrane source (A3, B8) | 50 to 100 ms | X |
| second source valve | the second voice on or off, two-voice playing | 30 ms | S |
| shaking finger over a port | vibrato or tremolo up to about 8 Hz | continuous | S |

---

## F. Shortlist logic (for step 7; not final)

The mechanisms whose grade most limits the reachable region, cheapest to
promote to M:

1. Strand chord in a section, or in a second flue (A4): does a strand in a
   flow make a usable tone, and is there any lock-in?
2. Tesla valve in a windway (D4): noise and pressure loss, or harmonics?
3. Feedback tube on the Straight section (D1): side branch only, or jet
   modulation too, and how big is g?
4. Double flue on one labium (C2): do the jets ever hold two modes?
5. Membrane sources: a dizi-type film port (B8) is the likeliest audible
   win; printed TPU lips (A3) or a printed free reed (A7) are the
   lyrebird's lesson and the most uncertain.

Plus the zero-risk one that needs no new physics: the player's lips on a
printed cup mouthpiece (A3), which turns the body into a bugle.
