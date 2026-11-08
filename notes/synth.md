# synth: the modular physical-model synthesizer

Brief v2, step 2. Code in `synth/`; this note holds the equations, the
choices behind them, and the validation against the recordings.
2026-10-31.

## How to run it

All commands from `D:\Source\DigitalSynth` with the `tmviz` env on PATH
(MSYS bash, per the user CLAUDE.md):

```bash
_ENV=/c/Users/User/.conda/envs/tmviz
export PATH="$_ENV:$_ENV/Library/bin:$_ENV/Library/usr/bin:$_ENV/Scripts:$PATH"
python -m synth render synth/instruments/v2_straight.json --pressure 300 --seconds 2 --out straight.wav
python -m synth.validate            # fit on Straight, predict Stub and Bulge, figure (minutes)
python -m synth.measure             # harmonic levels of the recorded long D5s
python synth/test_synth.py          # unit tests (or pytest synth in the printagent env)
```

Geometry JSON in, blowing pressure in, WAV out. The geometries of the three
recorded instruments are in `synth/instruments/v2_{straight,stub,bulge}.json`
(written by `synth.bore.write_recorded_geometries()` from the design files
and the calibration); the fitted jet constants are in
`synth/instruments/jet_fit_v2.json`; figure, WAVs and numbers in `synth/out/`.

## Architecture

**Every module is a one-port seen through its Thevenin equivalent for the
current sample.** Before a sample is solved, each linear module reports
(A, B) such that its pressure this sample will be p = A Q + B for whatever
volume flow Q it is given; afterwards it is told (Q, p) and updates its
state. Series connections add A and B; parallel connections combine as
admittances (A = 1 / sum(1/A_i), B = A sum(B_i/A_i)). So any series-parallel
network of linear modules collapses each sample to one (A, B), and a
nonlinear source (jet, reed, lip, valve) solves one scalar equation against
it. This is the companion-model method of circuit simulators. Modules
coupled only through a delay of at least one sample (a waveguide, a
feedback tube, a control tap) never need a joint solve, so an instrument
is a list of local solves stepped in order. That is what makes the system
modular: sources, resonators, couplers and delays from the catalogue plug
together without a global matrix.

Modules so far (`synth/core.py`):

| module | equation | discretisation |
|---|---|---|
| `Resistance(R)` | p = R Q | exact |
| `Inertance(M)` | p = M dQ/dt | trapezoidal: A = 2M f_s, B = -A Q_{n-1} - p_{n-1} |
| `Compliance(C)` | Q = C dp/dt | trapezoidal: A = 1/(2C f_s), B = A Q_{n-1} + p_{n-1} |
| `Series`, `Parallel` | Kirchhoff | exact |
| `Reflectance(Z(f), Zc)` | any linear one-port from its input impedance | reflection function, below |

**Reflectance (impedance convolution).** With a reference impedance Zc
(the bore's characteristic impedance rho c / S), define the incoming and
outgoing pressure waves p = p+ + p-, Zc Q = p+ - p-, and the reflection
function r(t) = IFFT[(Z - Zc)/(Z + Zc)]. Then
p-(n) = sum_k r(k) p+(n - k), and with h(n) = sum_{k>=1} r(k) p+(n - k):

    A = Zc (1 + r0) / (1 - r0),   B = 2 h / (1 - r0),   p+(n) = (p + Zc Q) / 2.

For a bore r(t) is short (one round trip with its losses, plus the echoes
of the side branch, holes and steps), so 40 ms of it (1920 taps at 48 kHz)
is complete; the reflection coefficient is rolled off above 0.75 of the
Nyquist frequency, where the 1D model means nothing, and the non-causal
residue is checked (4e-9 of the energy for the plain bore). Z(f) comes
from the existing 1D transfer-matrix model (`sim/voice.py`: Keefe lossy
cylinders, Keefe/Nederveen tone holes, the side branch, the stepped
bulge, unflanged radiation), so everything that model knows (and its
calibration) carries into the time domain.

## The jet-on-bore instrument

    JetDrive  ->  Series( Parallel(Inertance(M_mouth), Resistance(R_mouth)),  Reflectance(Z_bore) )

**Mouth.** The calibrated mouth end correction delta_m = 27 mm as an
inertance M = rho delta_m / S_bore, in parallel with
R = 2 Zc delta_m^2 / a^2, which gives the same low-frequency radiation
resistance as `bore1d` (0.5 (ka)^2 Zc) and stays bounded at high
frequency.

**Jet-drive source** (`synth/jet.py`; Verge et al. 1997, Fabre, Hirschberg
and Wijnands 1996, Auvray, Fabre and Lagrée 2012; review Fabre, Gilbert,
Hirschberg and Pelorson 2012). With Q the acoustic volume flow into the
pipe through the window, and the jet displacement eta and window velocity
v both counted positive into the pipe:

    windway        rho l_w dU/dt = P - rho U^2 / 2
    receptivity    eta(t) = (h / U) G v(t - tau),   v = Q / S_w,   tau = W / c_p
    flow split     Q_in = b H U (1 + tanh((eta - y0) / b))
    dipole source  p_src = +(rho delta_d / S_w) dQ_in/dt,   delta_d = (4/pi) sqrt(2 h W)
    vortex loss    p_los = -(rho / 2) (Q / (alpha_v S_w))^2 sgn Q
    each sample    p_src + p_los = A Q + B   ->   k Q|Q| + A Q + (B - p_src) = 0

h is the windway exit height (1.1 mm on head v2), H its width (10.5 mm),
W the cut-up (4.2 mm), S_w = W H the window, b = 0.4 h the jet's Bickley
half-width, c_p = 0.45 U the convection speed of the jet's disturbances,
G = exp(alpha_i W) the jet's amplification, y0 the offset of the jet's
centre line from the labium (the drawing gives 0.15 mm: the labium edge is
0.4 mm above the windway floor, the jet's centre 0.55 mm), alpha_v = 0.6.
The quadratic has the closed-form root Q = -2c / (A + sqrt(A^2 + 4k|c|)).
tau is at least 7 samples at 48 kHz for any blowing pressure up to
1.5 kPa, so the jet is explicit; only the loss term is implicit.
Turbulent breath noise is a low-passed random displacement added to eta
(rms `noise` x b, corner 4 kHz).

**Two modelling decisions, both forced by the physics.**

1. *The sign of the source.* Fabre et al. write p_src with a minus sign
   because they count the window velocity outward. In a consistent
   convention the jet pumping flow into the pipe drives the window flow
   into the pipe. With the minus sign the model's first register comes out
   at a Strouhal number f W / U of 0.34 (D5 at 30 Pa), with the plus sign
   at 0.08 to 0.15, which is where real recorders play. Plus it is.
2. *Constant amplification.* A frequency-dependent growth rate (Bickley
   sinuous mode, alpha_i b = kappa s (1 - s/s_c), s = omega b / U) is
   implemented (`gain_model="bickley"`) but makes the jet prefer the upper
   bore modes at every pressure; the literature's models use a constant
   alpha_i (here alpha_i h, fitted), and so does the default.

**Regime selection.** Several regimes are stable at one blowing pressure
(hysteresis is the rule in flue instruments). At low pressure the attack
can land on a high regime driven by the jet's second hydrodynamic mode
(f tau near 1.25, the squeak a recorder makes when tongued too softly).
A render can nudge the jet at a chosen frequency for its first 10 ms
(`seed_hz`), the model's stand-in for the player's attack; the validation
seeds the first register, as the player did.

**Radiation.** The far field of the window and the foot as two monopoles,
p = rho / (4 pi r) dU/dt, with the window flow -Q and the foot flow
U_foot = Q / (C z_L + D) from the bore's chain matrix. The WAV holds their
coherent sum at the geometry's mic distances (0.40 m from the window,
0.48 m from the foot by default). For comparison with recordings the
spectra of the two are added in power: their interference at a single point
swings the even harmonics by 10 to 15 dB with mic positions we do not know,
and the room averages it anyway.

## Validation (decision 4)

`python -m synth.validate`; figures `synth/out/validation_D5_v2.png` and
`synth/out/validation_register_v2.png`, numbers in
`synth/out/validation_D5_v2.json`, WAVs of the model's D5 and crescendo on
each section beside them.

### What the recordings say, and how far they can be trusted

The instrument recorded on 2026-10-30 is head **v2** (windway exit 1.1 mm,
cut-up 4.2 mm, labium 0.15 mm inside the jet's centre line), not the v3
numbers in the brief; `synth/instruments/v2_*.json` use v2.

Three things about the data decided how the comparison is done:

1. **Breath moves the harmonics more than the sections do.** On the
   Straight alone, H3 of D5 is -19 dB on the first scale note, -14 on
   another take and -28 to -34 on the long D. One long note per section
   is therefore not a fair comparison. The measured value used is the
   median, with quartiles, over **every first-register D5 frame** in each
   video (scale notes, long Ds, crescendo starts; 0.1 s Hann frames every
   50 ms, tonal, f0 545 to 600 Hz, fundamental above the second harmonic):
   600 to 660 frames per section.
2. **The upper harmonics of the Straight and the Stub sit in the breath
   noise.** Between harmonics 3 and 5 the breath-noise floor is 31 to
   41 dB below the fundamental, within 1 to 8 dB of the measured H4 and H5
   on the Straight, and of H3 to H5 on the Stub. A peak picked there reads
   the noise at least as much as the harmonic. The model is given breath
   noise of its own and its output is analysed by the same code, so this is
   compared like with like, but it means those harmonics carry little
   information.
3. **The section differences that stand clear of both are**: the Bulge's H3
   about 13 dB above the Straight's, its H4 about 9 dB above, and H2 on the
   Stub and Bulge about 5 dB above the Straight's. At matched loudness
   (2 dB bins of frame level) the Bulge's H3 lead holds in every bin, so it
   is not a breath artefact. The Stub's H3 deficit (about 3 dB in the
   pooled medians, 5 to 8 dB on the long Ds) is real in sign but the
   measured Stub H3 is in the noise, so its size is a lower bound.

Pooled medians, dB re H1 (quartiles in `validation_D5_v2.json`):

| section | H2 | H3 | H4 | H5 | H6 |
|---|---|---|---|---|---|
| Straight | -11.5 | -28.6 | -29.6 | -27.5 | -27.2 |
| Stub | -6.5 | -31.6 | -25.7 | -25.7 | -25.3 |
| Bulge | -6.5 | -15.1 | -20.9 | -26.0 | -26.9 |

### The fit, and why it is an ensemble

The Straight's H3..H6 are close to the noise, so the Straight alone cannot
say how hard the jet saturates: different combinations of labium offset,
amplification and blowing pressure fit it about equally well and predict
different things on the other sections. So `validate.py` runs a grid over
the jet's free constants and the unknown blowing pressure P (plus a
recording-chain tilt in dB/octave, a linear filter common to all three
videos: phone, room, directivity), scores each point on the Straight only,
and carries **every point within 1.5 dB rms of the best** forward as an
ensemble. Stub and Bulge are then rendered with the same points: the best
point's prediction and the ensemble's range. Nothing is refitted on Stub
or Bulge. The model's output is analysed by the same frame code as the
recordings (window and foot added in power, 0.1 s frames, peak picking,
breath noise included).

**Run 1 (alpha_v fixed at the literature 0.6; `synth/out/run1_alpha_v_fixed/`).**
Grid over y0 (0.05 to 0.45 mm), alpha_i h (0.2 to 0.6), noise, P (150 to
700 Pa), tilt (0, -3, -6 dB/oct): 900 renders.

- Straight: best fit 2.5 dB rms (y0 0.25 mm, alpha_i h 0.20, P 470 Pa,
  tilt -3 dB/oct), only 5 grid points within 1.5 dB of it.
- Stub, predicted, H2..H5 model minus measured: -18, -15, -6, -4 dB.
- Bulge, predicted: -16, -15, -12, -7 dB.
- The measured Stub and Bulge medians lie outside the ensemble's range for
  H2, H3 and H4.

**Fails decision 4**, and the reason is visible in the numbers: the best
point sits on the grid's edge (the smallest amplification), just above the
oscillation threshold. There the note's amplitude, and with it every
harmonic, swings with any small change in the bore's first resonance, so
the Stub and the Bulge come out 10 to 15 dB darker than the Straight,
where the recordings have them brighter. The fit is driven there because,
blown well above threshold, the model with alpha_v = 0.6 gets its
amplitude from the jet's tanh saturation and makes far more harmonics than
the real Straight has. In the recorder literature the amplitude is set
mostly by vortex shedding at the labium (the alpha_v loss), with the jet
still nearly linear. alpha_v is one of the jet's free constants, so run 2
fitted it on the Straight with the rest.

**Run 2 (alpha_v free: 0.25, 0.4, 0.6; `synth/out/run2_alpha_v_free/`).**
The best point is the same (alpha_v back at 0.6, alpha_i h 0.20, P
470 Pa) and the predictions identical. The vortex-loss explanation is
ruled out.

The amplitude check that followed shows it was not a threshold effect
either: at the same constants the three sections oscillate within 1 dB of
each other in window pressure and jet displacement, yet the model's H2
falls 5 to 9 dB and its H4 12 to 15 dB on the Stub and Bulge, in every
parameter set tried. The reflection functions reproduce the frequency-
domain impedances of all three sections to 0.3 % at harmonics 1 to 5, so
the time-domain representation is not the cause. The passive admittance at
2f is in fact 3.8 dB *higher* on the Bulge than on the Straight. The
harmonics are being shaped by the jet's own feedback at 2f and 3f, whose
phase is set by the convective delay W / c_p, so c_p/U, held at 0.45,
was freed next.

**Run 3 (c_p/U free: 0.35, 0.45, 0.55; the files at the top of `synth/out/`).**

| | H2 | H3 | H4 | H5 | H6 |
|---|---|---|---|---|---|
| Straight, model minus measured (fitted, 2.1 dB rms) | -0.7 | +3.4 | -2.8 | -1.1 | +0.9 |
| Stub, model minus measured (predicted) | -13.3 | -15.7 | -7.8 | -3.6 | -3.1 |
| Bulge, model minus measured (predicted) | -12.3 | -13.0 | -12.8 | -7.4 | -3.8 |

Best point: y0 0.35 mm, alpha_i h 0.27, c_p/U 0.35, noise 0.06 b,
P 700 Pa, chain tilt -3 dB/octave (c_p/U and P both on their grid edges).
9 points within 1.5 dB of it. The measured Stub and Bulge medians are
outside the ensemble's range at H2, H3 and H4 (H5 is inside, and in the
noise). The ensemble member that comes closest on all three sections at
once (a check of the model's reach, not a fit) is still 7 to 12 dB too
dark on the Stub and Bulge at H2 to H4.

**Register** (`validation_register_v2.png`): in a crescendo the model holds
the first register from about 150 Pa to 1.5-1.7 kPa on every section, then
goes to the octave on all three. Nudged into the twelfth, the Straight
falls back to the first register and the Stub goes to the octave at every
pressure from 1 to 3 kPa. Measured: Straight and Bulge overblow to the
twelfth on a crescendo, the Stub only ever to the octave.

### Verdict: decision 4 is not met on v2

| criterion | result |
|---|---|
| Straight harmonics fitted to about 5 dB | yes: 2.1 dB rms over H2 to H6 |
| Stub predicted to about 5 dB, H1 to H5 | **no**: H2 -13, H3 -16 (measured H3 is in the noise, so that error is a bound), H4 -8, H5 -4 |
| Bulge predicted to about 5 dB, H1 to H5 | **no**: H2 -12, H3 -13, H4 -13, H5 -7 |
| Bulge brighter than Straight at H3 (+13 dB measured) | **no**: model has it about equal |
| Stub darker than Straight at H3 | yes in sign (model -22 dB, measured about -3 dB, in the noise) |
| Stub's register change (octave, not twelfth) | half: the Stub goes to the octave and cannot hold the twelfth, but so do the Straight and Bulge in the model |
| first-register range | **no**: model about tenfold in pressure, the v2 head "only at the softest breath" |
| pitch | model D5 is 580 Hz on Straight against 562 to 573 measured: 20 to 50 cents sharp, about the take-to-take spread; not a target |

The failure is robust: it survives freeing alpha_v, c_p/U, the labium
offset, the amplification, the pressure and a recording-chain tilt. So it
is structural, not a fitting accident. Downstream, per decision 4, nothing
the jet-on-bore model says about timbre is trusted yet, and every
jet-driven result in steps 3 to 5 would carry that caveat.

### What the failure points at

1. **The model's harmonics depend on the jet's feedback at the harmonics,
   and the real instrument's seem not to.** The measured section
   differences have the sign of the bore's passive admittance at the
   harmonic (the Bulge raises it at 2f and 3f, and is brighter); the
   model's do not. A real jet's response falls off at the harmonics: the
   disturbance is diffused across a jet that thickens downstream
   (b grows roughly as x^(2/3) for a free Bickley jet, about doubling
   across a 4 mm cut-up), and the convection speed itself varies with
   frequency. In the model the jet passes 2f and 3f with the same gain and
   a pure delay, so the harmonic feedback loops are as strong as the
   fundamental's. The likely fix is a jet whose receptivity and
   amplification fall with frequency (low-pass rather than the high-pass
   Bickley form tried in `gain_model="bickley"`), which would also narrow
   the first register. That is a change to the source model, made and
   fitted on the Straight, then tested on the others as before.
2. **H2 rises by the same 5 dB on both the Stub and the Bulge**, although
   their acoustics at 2f differ (passive: -1.2 dB and +3.8 dB). A shift of
   the block (the jet's offset from the labium, which sets H2) between
   videos would do this: the head comes off for every section swap. The v3
   recording can test it by ending with a second Straight take
   (Straight, Stub, Bulge, Straight).
3. **The v2 head was hard to play** (the owner: v3 is much better
   controlled). A head whose first register exists only at the softest
   breath is played near its regime boundary, the most model-sensitive
   place there is. v3 is the better test bed, and the validation will be
   repeated on it: `python -m synth.validate --head v3 --recordings
   straight=...,stub=...,bulge=...`.

### Prediction for v3, made before its recording

`python -m synth.validate --head v3 --predict-only` renders the run-3
constants (fitted on the v2 Straight) on the v3 geometry (body 258.6 mm,
cut-up 5.5 mm, exit 1.0 mm, labium 0.1 mm inside the jet's centre line;
passive D5 587.5 Hz): `synth/out/prediction_D5_v3.png`, `.json`, and
`model_v3_*_D5.wav`. H2..H6, dB re H1, at the fitted pressure (and the
range for P x 0.7 to 1.4):

| section | H2 | H3 | H4 | H5 | H6 |
|---|---|---|---|---|---|
| Straight | -19 (-24..-21) | -34 (-29..-17) | -26 (-29..-11) | -31 (-25..-23) | -38 (-27) |
| Stub | -22 (-23..-22) | -46 (-47..-35) | -32 (-37..-17) | -33 (-29..-28) | -39 (-35..-32) |
| Bulge | -19 (-25..-23) | -37 (-33..-23) | -28 (-31..-20) | -38 (-36..-32) | -43 (-36..-34) |

Given the v2 result this prediction is expected to fail in the same way
(the Bulge no brighter than the Straight). It is recorded here so the v3
recording is a test, not another fit.

## Validation on v3 (recordings of 2026-11-01)

Five videos in `3DParts/recorder_set/`, WAVs extracted beside them
(`ffmpeg -i X.MOV -vn -ac 1 -ar 48000 -c:a pcm_s16le X.wav`): head + voice
sections alone, then Straight, Stub, Bulge, Straight again, each with the
scale, a breath ladder on D5 (soft, medium, loud), the long D, a crescendo
and deliberate overblows, twice.

### What v3 sounds like

v3 is a different instrument, and a far richer one. Median over all
first-register D5 frames (the first-register test now asks that the
fundamental stand 15 dB clear of the spectrum between H1 and H2, because
on v3 H2 often equals or beats H1; v2's numbers barely move with the new
test), dB re H1:

| | frames | H2 | H3 | H4 | H5 | H6 |
|---|---|---|---|---|---|---|
| v3 Straight (first video) | 1126 | -3.9 | -6.0 | -15.5 | -22.6 | -26.4 |
| v3 Straight (last video) | 352 | -1.7 | -10.9 | -23.7 | -22.4 | -32.6 |
| v3 Stub | 874 | -2.1 | -24.0 | -9.1 | -25.1 | -26.2 |
| v3 Bulge | 792 | +1.8 | -3.4 | -13.6 | -28.9 | -25.3 |
| v2 Straight, for comparison | 723 | -11.3 | -27.2 | -29.0 | -27.1 | -26.9 |

- **The Stub's notch is now plain**: H3 13 to 18 dB below the Straight's
  (the passive design figure was -19 dB). On v2 it was buried in the
  breath noise.
- **The Stub's H4 is 6 to 15 dB above the Straight's**, which the passive
  model does not predict (it gives -1 to -4 dB at 4f).
- **The Bulge is brighter than the Straight at H2 and H3** by 4 to 8 dB
  (v2: H3 +13).
- **The two Straight videos differ** by 2 dB at H2, 5 dB at H3 and 8 dB at
  H4. That is the floor for any section difference: breath, block and
  player between the first and last video of one session. The common
  +5 dB H2 of Stub and Bulge seen on v2 is about this size.
- **Register**: Straight and Bulge overblow to the octave and to the
  twelfth (A6, 1763 to 1813 Hz); the Stub to the octave and to D7
  (2380 to 2430 Hz, the fourth mode), never to the twelfth.

### Calibration (`analysis/calibrate_v3.py`, `design/calibration_v3.json`)

As built (mouth correction 27 mm, holes at the design's acoustic
diameters) the v3 scale is within 16.8 cents rms of the model, against a
take-to-take spread of 20 to 30 cents: v3 is in tune. The mouth correction
alone refits to 25.5 mm (13.4 cents rms), shorter than v2's 27 mm as a
longer window should make it; a residual hole offset (-0.7 mm) buys only
another 3 cents and is not used. The v3 geometries use 25.5 mm (passive D5
590 Hz; measured 587 to 591). Head + section alone was played, but which
note belongs to which section was spoken, not written; with the model's
1379 / 1291 / 1336 Hz (Straight / Stub / Bulge) against measured 1301,
1283, 1352 Hz in playing order, two match within 21 cents and one does not
under any assignment. Left open.

### The pre-registered prediction failed

The v2-fitted model rendered on v3 (made 2026-10-31, before the
recording; `synth/out/prediction_D5_v3.json` now carries the scores) is
8 to 34 dB too dark at every harmonic of every section: model minus
measured H2..H6 on the Straight -15, -28, -11, -8, -12. The v2 fit sat
just above the oscillation threshold; v3 is played far above it.

### v3 fit, constant jet gain (`synth/out/v3_run1_constant_gain/`)

Grid shifted toward stronger drive (y0 0 to 0.4 mm, alpha_i h 0.27 to
0.8, c_p/U 0.35 to 0.55, P 200 to 1000 Pa), fitted on both Straight videos
pooled (1471 frames).

| model minus measured | H2 | H3 | H4 | H5 | H6 |
|---|---|---|---|---|---|
| Straight (fitted, 2.9 dB rms) | +1.5 | -2.9 | -5.5 | -0.9 | -0.7 |
| Stub (predicted) | -5.4 | -10.1 | -23.1 | +6.3 | +9.6 |
| Bulge (predicted) | -7.7 | -9.4 | -12.9 | +7.2 | -1.7 |

Best point y0 0.4 mm, alpha_i h 0.35, c_p/U 0.35, P 1000 Pa (two on grid
edges), 11 points in the ensemble. The Stub's notch is there and in the
right direction (model Stub minus Straight at H3 -24 dB, measured -17),
but the model again makes the Stub and Bulge darker at H2 and H4 where
the recordings make them brighter, and misses the Stub's H4 by 23 dB.
**Decision 4 is not met on v3 either.** The register is half right: the
model's Straight and Bulge visit the twelfth and its Stub jumps to the
fourth mode, never the twelfth, which is the measured pattern. But it does
this at low pressure, on the attack, not as the overblow of a crescendo.

### v3 fit, a jet whose response falls at the harmonics (`synth/out/v3_run2_lowpass_gain/`)

`gain_model="lowpass"`: G = G0 / (1 + (s/s_lp)^2), s = omega b / U, as a
zero-phase FIR (the fused kernel now runs it; a test checks it against the
generic kernel). Grid as before plus s_lp 0.15, 0.3, 0.6.

| model minus measured | H2 | H3 | H4 | H5 | H6 |
|---|---|---|---|---|---|
| Straight (fitted, 2.9 dB rms) | +2.0 | -5.7 | -1.9 | +1.2 | +0.1 |
| Stub (predicted) | -7.5 | -8.6 | -17.0 | -3.6 | -8.7 |
| Bulge (predicted) | -9.5 | -7.5 | -8.8 | -6.8 | -9.0 |

Slightly better (the measured H3 of both sections now lies inside the
45-point ensemble), still not within 5 dB. Not met.

### A direct test of the feedback hypothesis: rejected

On D5 the jet's Strouhal number s at the fundamental is only 0.043, so a
corner of 0.3 barely touches harmonics 2 to 4. At one fitted point
(y0 0.3 mm, c_p/U 0.45, P 700 Pa) the corner was lowered step by step with
G0 raised to keep the fundamental's gain, and the section *differences*
watched:

| s_lp | Stub - Straight, H2 H3 H4 | Bulge - Straight, H2 H3 H4 |
|---|---|---|
| measured | +1.3, -16.5, +8.1 | +5.3, +4.2, +3.6 |
| constant gain | -8.4, -19.1, -7.3 | -6.4, +2.4, -3.5 |
| 0.1 | -8.9, -14.8, -6.8 | -6.7, +7.6, -4.0 |
| 0.05 | -11.0, -6.1, -8.4 | -8.2, +17.0, -6.4 |
| 0.02 | -16.6, -17.2, -15.2 | -10.5, +7.5, -11.7 |

Suppressing the jet's harmonic feedback moves the Bulge's H3 lead up to
and past the measured value, but drives H2 and H4 of both sections further
the wrong way. So the harmonic feedback is not what darkens them. In every
model variant tried (constant, Bickley, low-pass gain; alpha_v and c_p/U
free) **inserting either section lowers the model's H2 by 6 to 17 dB and
its H4 by 3 to 15 dB**, while the recordings have them unchanged or
higher. That one robust disagreement is the open problem.

### Where this leaves decision 4, and what would settle it

**Not met, on either head.** The jet-on-bore model reproduces the
Straight (2 to 3 dB rms after fitting), the Stub's H3 notch in sign and
roughly in size, and the pattern of upper regimes (twelfth on Straight and
Bulge, fourth mode not twelfth on the Stub). It does not predict the even
harmonics of a modified bore. Per decision 4, timbre predictions for
designs that change the bore near the window stay untrusted.

Candidate causes, cheapest to test first:

1. **Blowing pressure is unmeasured.** Every comparison assumes the player
   blew the same on each section; a player compensates by ear, and on the
   model brighter means harder. A water U-tube manometer (a clear tube, a
   ruler, a hypodermic or 1 mm tube into the mouth corner or a tapping
   drilled into the windway entrance; no electronics) would turn P from a
   fitted nuisance into data. Most valuable single addition.
2. **Nonlinear flow at the section.** The junction is 34 mm from the
   window, near the bore's velocity antinode. The Bulge's 45-degree steps
   and the Stub's 4 mm neck have sharp edges where the flow can separate,
   and an expansion and a contraction lose differently, which rectifies
   and makes even harmonics. The linear 1D section model has none of this.
   It can be added as a quadratic, direction-dependent loss at the
   junction, fitted on nothing, and checked against the sign of the H2
   change.
3. **The head's own radiation and window flow.** The model radiates the
   window as a simple monopole; a near-field contribution of the jet and
   the labium edge would weight H2 differently. Hardest to test without
   CFD (brief step 6).

The model is good enough, today, for what does not depend on it: passive
pitch and resonance placement (the 1D model, calibrated on v3 to 13 cents),
notch placement (the Stub), and which regimes a bore makes available.

### Junction loss at the section (`synth/junction.py`): ruled out

The bore can now be cut at any point: a lossless waveguide from the mouth
to a node, the rest of the bore beyond as its own reflection function, and
at the node a quadratic, direction-dependent separation loss on the main
line and/or a side branch with its own (possibly asymmetric) neck loss.
A test checks that the cut with zero loss leaves the resonances unchanged
(after fixing a one-sample short return path).

The magnitudes decide it before any run: at the v3 best fit the air at the
junction moves at 1.8 m/s peak (0.5 mm stroke), so ½ρξu² is 0.4 Pa for
the Bulge's 45° steps (ξ ≈ 0.15) and 3 Pa even for a sharp orifice,
against acoustic pressures of hundreds of pascals there. The Stub's neck
at the third harmonic (about 2 m/s) gives a nonlinear resistance about
15 % of the stub's viscous one. Runs (`synth/out/junction_loss_v3.txt`):
at the physical coefficients nothing changes (0.2 dB); at 10 times
nothing; at 100 times the Stub's notch is 4.5 dB shallower and its H4
2 dB higher (both toward the recording) but H2 does not move, and a
one-sided (rectifying) loss on the Bulge does not raise H2 either. Not the
cause of the even-harmonic disagreement, which stays open.

## The catalogue as modules (brief step 3), and a gallery to hear them

Code: `synth/sources.py` (PressureValve for reed and lips, FreeReed,
WakeOscillator for Aeolian strands, noise_port, TwinJet, ClosedEndBore
for a body driven at a closed end), `synth/branches.py` (MembranePort,
FeedbackTube, FreeReedPort, each a branch for the junction node),
`synth/gallery.py` (one rendering per mechanism, `python -m synth.gallery`),
`synth/gallery_page.py` (the listening page). Each module has a physics
check against its textbook frequency in `synth/test_modules.py`; all 25
tests pass (`pytest sim synth` in the printagent env).

Listening page (private): https://claude.ai/artifact/QWnwSo3ZaQ21X4WexLvm7u
WAVs, manifest and index in `synth/out/gallery/`.

| module | physics check (`test_modules.py`) | what the gallery showed |
|---|---|---|
| single reed on the reed head + v3 body | plays 3 to 5 % below the first impedance maximum, odd harmonics dominant | D to G speak at 257 to 329 Hz, clarinet-like; A to C# squeal at the reed's own resonance: the flute's holes are too large for a reed |
| lips on a 15 mm cup mouthpiece | lock within 7 % of the bore resonance they are set near (set f_lip 10 % below: outward striking) | a bugle call on modes 2 to 5 at 3.5 kPa; the surest new source |
| free reed, PLA and brass tongue, free air | plays within 1.5 % of its own f1 at any pressure | PLA starts near 1 to 1.5 kPa, brass under 0.5 kPa; strong second harmonic. The flutter force that drives it is phenomenological (X) |
| free reed in the bore wall (FreeReedPort) | linearised as a Norton source (a one-sample-late flow source ran away at Nyquist) | its open slot damps the bore's first mode so the jet cannot hold it, and when it sounds it captures the window flow. Beside the bore it is a true second voice |
| Aeolian strand (wake oscillator) | sheds at St U / D within 3 % | 0.8 to 1.8 mm strands in a 15 to 32 m/s swell glide 1.7 to 8 kHz; about 19 dB under the whistle; no lock-in |
| noise port | (level is an order-of-magnitude estimate) | about 20 dB under the whistle |
| jet on a Helmholtz cavity (ocarina) | network rings within 2 % of 1/(2π√(MC)) | 2020 to 2325 Hz over 0 to 4 holes; the jet pulls it about 15 % sharp of the passive cavity |
| two flues, one window | (none) | at low pressure upper regimes, then the first register and its octave; a two-regime state not clearly found |
| film port (dizi) | small-amplitude resonance at f_film within 3 % | a stiff film (1.5 kHz, 30 µm slack) buzzes and adds a few dB of upper partials; a slack, heavy one detunes the bore like a mass-loaded hole and throws the jet off D5 |
| feedback tube to the windway | closed quarter-wave branch within 3 % | moves the first mode to 552 Hz and makes the jet hold two regimes at once (552 Hz under 3064 Hz, sidebands 552 Hz apart): a multiphonic, unexpected. Feeding 30 % of its pressure to the jet adds 11 dB to the 552 Hz voice. A Tesla-like entrance (ξ 0.3 in, 3.0 out) is within 0.2 dB of a symmetric one of the same mean loss: no rectification |
| reed, cross fingerings | (none) | both lock to a harmonic series (364, 401 Hz): edgy, not a multiphonic |

Design consequences, for the owner's one-material-plus-skill principle:

1. The player's lips on a printed cup are the cheapest new voice, pure
   skill, no new material.
2. A self-pitched voice in PLA is marginal (high threshold, short life);
   a brass or spring-steel tongue is the one place a second material buys
   a mechanism.
3. A second voice cannot share the bore through an open slot: it needs a
   valve that closes when silent (a beating reed, lips) or its own filter.
4. Strands, slits and Tesla channels are colours at best; the Tesla
   channel's rectification is inaudible.
5. The feedback tube's multiphonic is the most interesting surprise and
   the most speculative: the print to test first among the new ideas.

What is not modelled: edge tones without a resonator (hydrodynamic
feedback, A5), coupled chambers and lattices as separate modules (B5, B9,
reachable through the 1D model's geometry only for a single branch),
conical bores in the time domain, sympathetic strands in the bore (B6, a
push-back by estimate), flap valves between cavities (C4).

## Test print 1: cup mouthpieces and section D, predicted before printing (2026-11-01)

Code: `synth/testprint.py` (`python -m synth.testprint all`, tmviz env, about
two minutes on 16 cores). Predictions: `synth/out/testprint/predictions.md`
(full tables) with WAVs beside it; the part spec for the parts session:
`design/testprint.json`. Both parts use the v3 joint (tenon 16.4 mm,
socket 16.6 x 14.5 mm), so they go on one plate: two cups, section D,
plug and (optionally) printed tubes.

### Lip model corrected on the way

- The swept flow of the moving valve had the reed's sign for the lips too;
  for an outward valve that pumps energy in. With the energy-consistent
  sign (`qsw = -s_dn s_r v`) the one-mass outward lip hardly sustains the
  upper modes, and it was the wrong sign that let the gallery's bugle call
  play them.
- Lips are now a sideways (+,+) valve (Cullen et al. 2000, Yoshikawa 1995
  near threshold), mass 1.5 kg/m2 at 300 Hz, falling as 1/f_lip as the lips
  tighten, Q 3. Mean flow 0.05 to 0.4 L/s at 3 kPa (the old lips blew
  2 L/s). Set 15 % above the target peak (`sources.LIP_TUNE`), they lock
  within 10 to 50 cents of the cup's modes 2 and 3 (`test_modules.py`).
- Re-rendered the gallery's lips clip; the published listening page still
  holds the old one.

### Cups (grade S)

Two cups: 'small' (rim 13 mm, 0.45 cm3, throat 3.6 mm, popping frequency
2.4 kHz) and 'wide' (rim 16 mm, 0.95 cm3, throat 4.4 mm, 2.0 kHz). On
section A + body the lips see a closed-open cylinder. Impedance peaks for
the D fingering: small cup 321, 957, 1586 Hz; wide cup 318, 944, 1546 Hz.
The finger holes move them as a scale, so this is a cylindrical cornett in
D: first-register D4-ish to E5, second register a twelfth up. Straight on
the body (no section) everything is about 5 semitones higher (D fingering
438, 1307 Hz).

A lip glide (lip resonance swept 150 to 1800 Hz at 3.5 kPa) shows two kinds
of note:
- **The first register is not a slot.** The pitch follows the lips
  continuously from about 150 Hz up to the first peak (321 Hz): a
  trombone-pedal-like bendable register.
- **Modes 2 and 3 are slots.** Mode 2 holds 885 to 955 Hz over lip
  resonances 881 to 1630 Hz, and mode 3 holds at 1541 to 1553 Hz.

The wide cup glides over the same ranges with slightly lower slots.

### Section D (passive grade S, jet behaviour grade X)

Section A with a 4 mm neck at x = 57 mm from the labium into a 6.1 mm
socket. A silicone tube (4 mm ID) pushed into the socket is closed where
the player pinches it, so its length is a lever.

The first table is the passive physics. The side tube's quarter-wave
resonance splits the bore's first mode:
- **Shorter than about 110 mm:** D5 flattens, by up to 50 cents.
- **Around 130 to 160 mm** (the tube's quarter-wave frequency near D5):
  two shallow modes. This is the wolf zone.
- **Longer than about 180 mm:** the upper split mode, a little sharp of
  D5, is the deep one.

What the fitted jet does with it, at 1000 Pa:
- **60 mm:** 585 Hz (D5 −8 cents), 83 dB.
- **90 mm:** 579 Hz (−25 cents).
- **110 mm:** 571 Hz (−48 cents).
- **120 to 130 mm:** two voices, 555 to 565 Hz with a 3.05 kHz component.
- **140 to 160 mm:** the first mode collapses, about 20 dB quieter (61 dB),
  breaking to D6 or two voices; at 1400 Pa it settles on D6.
- **180 mm:** 612 Hz (D#5 −29 cents).
- **200 mm:** 605 Hz.
- **240 mm:** 597 Hz (D5 +28 cents).

Position matters less than length: 80 mm behaves like 57 mm, and 34 mm
needs a longer tube. An open far end only sharpens D5 by 20 to 30 cents.
Feeding the tube's pressure to the jet (the windway half, which needs a
head with a port) does little at 120 mm in this model.

Caution: the two-voice results at 700 Pa also appear on the plain Straight
in the fitted model (its high-mode window), so they are not the tube's.
The gallery's "multiphonic" (120 mm tube at 100 mm) is the same wolf zone.

### What the print checks

1. Section D plugged sounds like section A (control).
2. Pitch versus pinch length follows the passive table: flat below 110 mm,
   sharp above 180 mm, a weak or breaking note between. This is the main
   S-grade test.
3. Whether the wolf zone gives a usable multiphonic (X).
4. The cups: whether the first register bends rather than slots, and where
   modes 2 and 3 sit.
