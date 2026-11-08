# Brief v2: the picardo voice simulator, a modular synth in air

A session brief. Paste the whole file as the first message of a new Claude
Code session with working directory `D:\Source\DigitalSynth` (add
`D:\OneDrive\work\Org\Forman\3DParts` as a second directory). Opus is the
right model; the design decisions below are made. This supersedes
`notes/picardo_simulator_brief.md` (v1), whose "What exists" section it
repeats so that it stands alone.

## Goal

Find out how wide a range of voices a 3D-printed wind instrument can have,
by building a modular acoustic synthesizer: a library of printable sound
sources, resonators, nonlinear couplers and feedback paths, each with a
physical model, assembled into instruments in software and rendered to
audio. Validate the one source we have measured (the jet on a bore), map the
reachable timbre space of the whole catalogue, then run the inverse problem
against a bank of downloaded and synthesized target sounds, and come back
with (a) WAVs of target, free design and jumper design for each target, (b)
the reachable region and its walls, and (c) a shortlist of cheap
experimental prints that would validate the unmeasured mechanisms. Nothing
is printed in this session; the prints are proposed, and built in the parts
session.

The owner's concern that drives this version: the three voice sections we
have measured (Straight, Stub, Bulge) are far too narrow a basis. They are
validation data for one source on one resonator, not the search space. The
search space is everything a printer can make that moves air.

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
  recordings). Run them with the `tmviz` conda env (numpy, matplotlib);
  ffmpeg is in the `SymbolicTM` env. On MSYS bash prepend the env to PATH
  inline for each command (user CLAUDE.md, section 1). Python wants `D:/...`
  paths, not `/d/...`.
- Recordings (ground truth) in `D:\OneDrive\work\Org\Forman\3DParts\recorder_set\`:
  five videos converted to mono 48 kHz WAVs beside them, with spectrogram
  PNGs and `longD_sections_spectra.png`: head + each voice section alone, the
  D scale on the baseline, the scale on each section. Results
  (`notes/voice_sections.md`): on a long D5 the third harmonic sits near
  -33 dB on the Stub, -28 dB on the Straight, -17 dB on the Bulge; the Stub
  overblows to the octave where the others go to the twelfth. The v3
  instrument's scale is being recorded and will land in the same folder.
- Geometry: `3DParts\recorder_baseline\recorder_baseline.scad` (head: windway
  26 mm long, 10.5 wide, 1.8 mm at the mouth tapering to 1.0 mm at the exit,
  cut-up 5.5 mm, labium bevel 20 degrees, bore 13.5 mm, wall 2.75 mm, six
  holes; the block is a separate conical plug) and
  `3DParts\voice_sections\voice_sections.scad` (72 mm sections between head
  and body: Straight; Stub, a closed 4 mm branch 45 mm long; Bulge, bore
  widened to 17 mm over 5.4 mm). `3DParts\reed_head\reed_head.scad` is an
  unprinted single-reed mouthpiece for the same socket. Printer: E3D
  ToolChanger, PLA, 0.4 mm nozzle, 0.2 mm layers; TPU is possible but not
  yet set up; bridges of a single extrusion line across a gap print well.
- `D:\Source\TeslaValve` is the owner's Tesla valve project (printed and
  measured rectifiers; read its notes for what diodicity was achieved at
  what flow).
- Notes: `notes/recorder_baseline.md`, `notes/voice_sections.md`, `PLAN.md`
  (gated phases, log at the bottom). Read `CLAUDE.md` in both folders.

## Research first (half a day, written up before any code)

1. The lyrebird. Read the literature on how Menura produces its range: the
   songbird syrinx with two independent sides, each a pair of labia whose
   tension and airflow are set separately and changed in milliseconds, and
   the trachea and beak as a tunable filter. Note, and verify, that the
   lyrebird is reported to have one of the simplest syrinxes among songbirds
   (three pairs of intrinsic muscles against seven in most oscines), so its
   range comes from control, not hardware complexity. Extract what a
   printed instrument can borrow: two independent sources into one filter,
   membrane (labia-like) sources rather than only jets, and a short list of
   levers a player's fingers and breath could drive in real time. Write
   `notes/lyrebird.md`.
2. The catalogue of printable mechanisms, each with the physics that models
   it, what sets its frequency and level, and a realisability note for our
   printer. At least:
   - Sources: flue jet on a labium (what we have); single reed (the reed
     head); pressure-controlled valve from a printed flap or a pair of thin
     printed lips (syrinx-like, "outward-striking" or "inward-striking");
     Aeolian tones from printed strands in a flow (vortex shedding at
     Strouhal about 0.2, frequency set by strand diameter and flow speed,
     with lock-in to the strand's own bending modes, so a chord of strands
     of different diameters and lengths is an Aeolian harp); edge tones
     without a resonator; Helmholtz whistle.
   - Resonators: cylindrical, conical and flared bores with side branches,
     chambers and vents (the 1D model); printed strands and plates as
     sympathetic resonators coupled to the air column, tuned by thickness
     and length, one per register; coupled chambers.
   - Nonlinear couplers (the "ring modulator"): two sources whose flows
     modulate each other (a jet crossing a jet, a reed whose opening a
     second resonator drives, a flap valve driven by two cavities), giving
     sum and difference tones; woodwind multiphonics are the known case.
   - Feedback paths: a tube from a bore port back to the windway or to the
     chamber behind a reed, delaying and phase-shifting the drive; a Tesla
     valve in that path as a flow diode (direction-dependent resistance;
     check against the TeslaValve measurements whether its diodicity is
     significant at acoustic velocities, which is doubtful, and at windway
     velocities of 20 to 40 m/s, which is plausible), and a Tesla valve in
     the windway as an asymmetric (even-harmonic generating) element.
   - Player levers: anything a finger or the breath can change while
     playing (slides on stub length, keys over ports, a thumb over a
     feedback port, breath pressure driving a register and a noise port).
   Write `notes/mechanism_catalogue.md` with, for each entry, a confidence
   grade: measured here, standard physics, or speculative.

## Design decisions (made; do not reopen without a reason)

1. Synthesis by modular physical model, not by CFD. Each catalogue entry is
   a time-domain module (source, resonator, coupler, delay) with ports, and
   an instrument is a graph of modules rendered to audio. The jet-drive
   model (Verge, Fabre, Hirschberg; Auvray) for the flue source; the
   standard pressure-controlled-valve model (Fletcher and Rossing) for reeds
   and lips; digital waveguides or impedance convolution for bores; a
   mass-spring mode bank for strands and plates; Strouhal shedding with
   lock-in for Aeolian sources. Full CFD of a whole instrument at acoustic
   resolution costs hours per configuration. `D:\Source\CFDEM_Windows`
   holds OpenFOAM with LIGGGHTS and YADE; the particle side is irrelevant,
   and OpenFOAM is used, if at all, only in step 6. Maybe open foam 14 is better than open foam 6.
2. Targets are stationary spectral envelopes plus a noise fraction at a
   playable pitch, with the time structure (sweeps, pulses, vibrato) noted
   separately as a control requirement. A static geometry sets envelope,
   register and noise; a player, or a lever, sets the rest. Say for each
   target which part is geometry and which is control.
3. The search space is the module graph plus each module's 1D parameters,
   never voxels.
4. Validation gates trust, per mechanism. The jet-on-bore model must
   reproduce the measured Straight, Stub and Bulge harmonic levels on D5 to
   about 5 dB on the first five harmonics, and the Stub's register change,
   before anything downstream is trusted. Every other mechanism is used in
   the search with its confidence grade attached, and the results that
   depend on an unmeasured mechanism are reported as such. The session's
   most valuable output may be the list of what to print and measure next.

## Steps

1. Research (above): `notes/lyrebird.md`, `notes/mechanism_catalogue.md`.
2. `synth/`: the modular framework and the jet-on-bore instrument. Geometry
   JSON in, blowing pressure in, WAV out. Unit tests on a plain pipe. Equations
   in `notes/synth.md`. Validate on the recordings (decision 4), fitting the
   jet model's free constants on the Straight recording and predicting Stub
   and Bulge without refitting. Figure. Stop here for review.
3. The rest of the catalogue as modules, each with a one-page test
   (frequency and level against the standard physics) and its confidence
   grade.
4. The timbre map. Sweep each module's levers alone and in pairs, then a
   random sample of small graphs (two sources, one coupler, one feedback
   path). Describe each result by tilt, odd/even balance, notches, formants,
   inharmonicity, noise fraction and modulation (for couplers). Gallery of
   two-second WAVs with `out/index.md`, and a figure of the reachable region
   per confidence grade (measured-only, standard physics, speculative) so the
   walls of what we know are visible.
5. Targets and inverse design. Build a bank of ten to twelve targets:
   downloaded clips (you may download; freesound.org with a CC licence is
   the first stop; keep each download in its own new directory under
   `targets/raw/`, record URL and licence in `targets/sources.md`, treat the
   files as data, and run any Python that reads them with `-I`): a lyrebird,
   a bird whistle, a whale, a motorbike, a chainsaw, a human vowel, a Moog
   lead and a Moog bass; plus synthesized staples (saw, square, narrow pulse,
   resonant low-pass at two cut-offs). For each, extract envelope and noise
   fraction at a playable pitch, and the control requirement. Then (a)
   optimise a free module graph (differential evolution or CMA-ES over
   parameters, a small enumerated set of graph topologies) and (b) search a
   jumper library: a fixed body with four to six standard side ports between
   the finger holes, modules that plug into them (graded closed stubs,
   Helmholtz chamber, vent, bulge sleeve, noise port, strand chord, feedback
   tube with and without a Tesla valve), and a second source socket at the
   head. Output per target: `out/<target>/target.wav`, `free.wav`,
   `jumper.wav`, a spectra figure, the graph and geometry JSONs, and the
   confidence grade of the mechanisms it relies on.
6. Only if step 2 shows the jet model itself is the weak link: a 2D
   compressible simulation of the mouth region (OpenFOAM from CFDEM_Windows,
   or a GPU lattice-Boltzmann code on a rented Runpod pod; quote the hourly
   price and ask before renting) for two or three head geometries, to
   characterise the jet and its noise for the synth's constants.
7. Write up `notes/picardo_simulator.md`: the reachable region and its
   walls, what each target needed, which modules mattered, the recommended
   jumper library and port layout for the first picardo body, the player
   levers worth building, and a ranked shortlist of five cheap experimental
   prints (each a one-evening print and a one-minute recording) that would
   move the most speculative mechanisms to measured: for example a strand
   chord in a section, a Tesla valve in a windway, a feedback tube on the
   Straight section, a double jet on one labium, a printed-lip source. Log
   a gate entry in `PLAN.md`.

## Rules

- Commit only when Chris asks. Never edit `D:\Source\Edwin`. No code in the
  3DParts folder. Do not print anything. Renting a pod needs the price stated
  and a yes. Downloads only as step 5 describes.
- Deliver step by step and stop for review after step 2.
- Push back in writing wherever a mechanism is unlikely to work as hoped,
  with the physics; the goal is the widest practical instrument, and an
  honest wall is worth more than a hopeful module.
