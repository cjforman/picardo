# Brief: the picardo voice simulator

A session brief. Paste the whole file as the first message of a new Claude
Code session with working directory `D:\Source\DigitalSynth` (add
`D:\OneDrive\work\Org\Forman\3DParts` as a second directory). Opus is the
right model for it; the design decisions are already made below.

## Goal

Build a synthesizer that predicts the sound of the DigitalSynth whistle (the
"picardo" prototype) from its geometry, validate it against the recordings we
have, map the range of timbres the woodwind class can reach, then run the
inverse problem: for each of a bank of broad target sounds, find (a) the best
free airway geometry and (b) the best configuration of a plug-in "jumper"
library in a fixed body. Deliver WAV files of each target, its free-airway
emulation and its jumper emulation, with spectra, and a written account of
what the class can and cannot reach. Nothing is printed in this session; the
winning designs come back to the parts session to be built.

## What exists (read these first)

- `sim/bore1d.py`: 1D transfer-matrix model of a cylindrical bore with tone
  holes; `Flute`, `design()`. `sim/voice.py`: `VoiceFlute(branch=, bulge=)`
  adds a closed side branch (quarter-wave notch) and a local bore widening.
  Holes in the design JSON files are numbered from 1, `Flute` indexes from 0.
- `design/calibration.json`: the model calibrated to the measured scale,
  mouth correction 27 mm, printed holes play 1.1 mm smaller than drawn
  (`analysis/calibrate.py`). `design/recorder_v3.json` is the current body.
- `analysis/spectrum.py` (segments, plots, mean spectra) and
  `analysis/compare_sections.py` (overlays harmonic levels across
  recordings). Run them with the `tmviz` conda env (numpy, matplotlib).
  ffmpeg is in the `SymbolicTM` env. On MSYS bash prepend the env to PATH
  inline for each command (see the user CLAUDE.md, section 1). Python wants
  `D:/...` paths, not `/d/...`.
- Recordings (ground truth) in `D:\OneDrive\work\Org\Forman\3DParts\recorder_set\`:
  five videos converted to mono 48 kHz WAVs beside them, with spectrogram
  PNGs and `longD_sections_spectra.png`. Head + each voice section alone;
  the D scale on the baseline; the scale on each voice section. Results so
  far (`notes/voice_sections.md`): on a long D5 the third harmonic sits at
  about -33 dB on the Stub, -28 dB on the Straight, -17 dB on the Bulge; the
  Stub overblows to the octave where the others go to the twelfth. The v3
  instrument's scale is being recorded now and will land in the same folder.
- Geometry: `3DParts\recorder_baseline\recorder_baseline.scad` (head: windway
  26 mm long, 10.5 wide, 1.8 mm at the mouth tapering to 1.0 mm at the exit,
  cut-up 5.5 mm, labium bevel 20 degrees, bore 13.5 mm, wall 2.75 mm, six
  holes) and `3DParts\voice_sections\voice_sections.scad` (72 mm sections:
  Straight; Stub, a closed 4 mm branch 45 mm long 8 mm below the top
  shoulder; Bulge, bore widened to 17 mm over 5.4 mm). `3DParts\reed_head\`
  is an unprinted single-reed head for the same socket.
- Notes: `notes/recorder_baseline.md`, `notes/voice_sections.md`, `PLAN.md`
  (gated phases, log at the bottom). Read `CLAUDE.md` in both folders.

## Design decisions (made; do not reopen without a reason)

1. Synthesis by physical model, not by CFD. A jet-driven pipe is an
   oscillator: the jet from the windway crosses the cut-up, is deflected by
   the acoustic velocity in the mouth, and drives the bore at the labium; the
   bore's input impedance (which the 1D model already computes) closes the
   loop. Implement the standard jet-drive model (Verge, Fabre, Hirschberg;
   Auvray's later refinements) coupled to the calibrated 1D bore, rendered
   in the time domain (digital waveguide or impedance convolution), with
   breath noise as a turbulence source whose level follows jet velocity.
   This renders a second of sound in seconds, so sweeps and searches are
   cheap. Full CFD of the whole instrument at acoustic resolution costs hours
   per configuration and is useless for a map. `D:\Source\CFDEM_Windows`
   holds OpenFOAM with LIGGGHTS and YADE (particle-laden flow; the particle
   side is irrelevant here). Use CFD, if at all, only in step 5.
2. Targets are stationary spectral envelopes plus a noise fraction, not
   waveforms. What a static geometry sets is the envelope over the harmonic
   series at a given pitch, the register, and the breath-noise floor and
   colour. Pitch sweeps, amplitude envelopes and vibrato belong to the
   player; inharmonic partials are out of reach of a cylindrical bore (a
   flare or cone shifts them; the reed head gives odd harmonics). So "a
   chainsaw" becomes "bright, odd-heavy, high noise fraction", and that is
   fine.
3. The search space is the 1D parametrization, not voxels: bore profile
   (cylindrical, conical, flared segments), side branches (position, length,
   diameter, open or closed), local widenings, cut-up, windway exit height,
   and, as a second source, a noise port (a second windway feeding a side
   port, so hiss and tone share the resonator; the dual-head idea).
4. Validation gates the rest. The synth must reproduce the measured
   Straight / Stub / Bulge harmonic levels on D5 to within about 5 dB on the
   first five harmonics, and the Stub's register change, before any target
   work is trusted. Report the comparison as a figure.

## Steps

1. `synth/`: the physical model. Geometry in (a JSON like the design files,
   extended with sections, branches, head parameters), blowing pressure in,
   WAV out. Unit tests on a plain pipe (pitch within 1% of the 1D model's
   resonance, register flip with pressure). Document the equations in
   `notes/synth.md`.
2. Validate against the recordings (decision 4). Fit the two or three free
   constants of the jet model (jet velocity profile, vena contracta,
   turbulence gain) on the Straight recording, then predict Stub and Bulge
   without refitting. Figure plus a paragraph in `notes/synth.md`.
3. The timbre map. Sweep the basis levers one at a time and in pairs:
   cut-up, exit height, bore diameter, cone and flare, one closed stub
   (position, length), one open vent, one bulge, the noise port. Describe
   each sweep by its effect on tilt, odd/even balance, notches, formants and
   noise fraction. Produce a gallery of short WAVs and a figure of the
   reachable region in those descriptor coordinates. This is the "effective
   voice range" of the class.
4. Targets and inverse design. Build a bank of about eight targets that span
   the space: subtractive-synth staples (saw, square, narrow pulse, resonant
   low-pass sweep frozen at two cut-offs) generated in numpy, plus stylised
   bird whistle, whale tone, motorbike and chainsaw made the same way
   (do not download recordings; ask Chris for clips if real ones are
   wanted). For each target, extract envelope + noise fraction at the
   pitch the whistle can play, then (a) optimise the free 1D geometry
   (continuous: differential evolution or CMA-ES on the 1D model, the synth
   only to render the result) and (b) define a jumper library (a fixed body
   with four to six standard side ports between the finger holes; modules:
   closed stubs of graded length, Helmholtz chamber, open vent, bulge
   sleeve, noise port) and search the discrete configurations exhaustively.
   Output per target: `out/<target>/target.wav`, `free.wav`, `jumper.wav`,
   one spectra figure, and the geometry JSONs.
5. Only if step 2 shows the jet model is the weak link: a 2D compressible
   simulation of the mouth region (OpenFOAM rhoPimpleFoam from
   CFDEM_Windows, or a GPU lattice-Boltzmann code on a rented Runpod pod;
   quote the hourly price and ask before renting) for two or three head
   geometries, to characterise the jet and its noise, feeding the synth's
   constants. Not a replacement for the synth.
6. Write up: `notes/picardo_simulator.md` with the reachable region, what
   each target needed, which jumpers mattered, and the recommended jumper
   library and port layout for the first printed picardo body. Log a gate
   entry in `PLAN.md`.

## Rules

- Commit only when Chris asks. Never edit `D:\Source\Edwin`. No code in the
  3DParts folder. Do not print anything. Do not download files without
  asking. Renting a pod needs the price stated and a yes.
- Deliver step by step: synth, validation, map, targets. Stop for review
  after step 2 (the validation figure) before the map and targets.
- Keep every WAV short (two seconds) and normalised; keep a gallery index
  page (`out/index.md`) listing them with their descriptors.
