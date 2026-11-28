# DigitalSynth: a wind instrument whose voices are chosen by fingers

A 3D-printed fipple flute, somewhere between a recorder and an acoustic
metamaterial, played with lungs and fingers and nothing else. A mouthpiece
and fipple drive a jet of air into a *voice block* holding a set of resonator
cavities; a selector puts one cavity at a time into the air path, and each
cavity gives the note a different timbre, a *voice*. Downstream, a pipe with
recorder-style finger holes picks the pitch, so the voices are played like a
recorder. Digital because the digits do the choosing.

This is a generative-design project: simulation designs the cavities to a
target sound, the ToolChanger prints them, a phone measures them, and the
loop closes. Code lives here (`D:\Source\DigitalSynth`, git); every printed
part lives in its own job folder in the parts folder
(`D:\OneDrive\work\Org\Forman\3DParts\<name>\`) and is made with Edwin's
`/part` loop. Nothing here touches Edwin's code.

Phases are separated by review gates. One phase per turn; each ends with a
summary of what was made and what was checked, then waits for "proceed".

---

## 1. The physics, honestly

### 1.1 How a flue pipe makes a note

A recorder is a jet-driven resonator. Breath enters the *windway*, a thin
flat channel, and leaves it as a sheet jet about 1 mm thick and 10 mm wide.
The jet crosses the *window* (the "cut-up", 4 to 5 mm of open air) and
strikes the *labium*, a sharp edge. The jet is unstable: a sideways push at
the windway exit grows as it travels and arrives at the labium as a wave of
displacement, so the jet alternately blows into the bore and out over the
labium. On its own this produces an *edge tone*, whose frequency scales with
jet speed over cut-up distance and is weak and unstable.

In the instrument the jet does not run on its own. The acoustic flow in and
out of the window, which belongs to the standing wave in the bore, is what
deflects the jet at the windway exit. So the resonator steers the jet and the
jet feeds the resonator, and the pair lock to the bore resonance whose
impedance peak is strongest near the jet's natural frequency. Blowing harder
raises the jet speed, pulls the operating point up through the first peak
(the pitch sharpens a little, then the sound brightens) and finally jumps to
the second peak, the octave. The bore sets the pitch; the jet is the
nonlinear power supply and sets how, and how willingly, the note speaks.

The fipple is the hard part because it has to satisfy the jet (a windway
exit of about 1.0 to 1.2 mm, a cut-up near 4 mm, the labium edge aligned a
hair *above* the jet's centre line, a windway that converges slightly so the
jet is flat and laminar) at 0.2 mm layer resolution. Get it wrong by half a
millimetre and the thing hisses or overblows at a whisper. That is why the
baseline recorder comes first and stands alone.

### 1.2 What sets the timbre

A sustained recorder note is nearly periodic, so its timbre is the relative
strength of its harmonics plus a little breath noise. Three things decide
those strengths:

1. **The nonlinear drive.** The jet's inflow into the bore saturates (roughly
   a hyperbolic tangent of the jet displacement), which makes harmonics. A
   jet centred on the labium gives mostly odd harmonics; an offset jet gives
   even ones too. This is set by the fipple, so it is the same for every
   voice unless the voice block changes what the jet sees (see 1.4).

2. **How well the bore's higher impedance peaks line up with integer
   multiples of the fundamental.** The drive produces energy at 2f, 3f, 4f;
   the bore amplifies each only if it has a peak there. An open cylinder has
   peaks at nearly 1, 2, 3, 4 times f, so it supports all harmonics. A
   stopped cylinder has peaks at 1, 3, 5 times f and sounds hollow (the
   clarinet and the panpipe). A cone, or a cylinder with a taper or a
   bulge, shifts the higher peaks off the integers and the corresponding
   harmonics weaken. Rayleigh's rule says where: widening the bore at a
   pressure node of a mode lowers that mode's frequency, widening at a
   pressure antinode raises it, and the modes have their nodes in different
   places. This is the main honest lever for "shape changes the harmonic
   content".

3. **The tone-hole lattice cut-off.** The row of open finger holes acts as a
   high-pass leak: above a cut-off frequency (about 1.5 to 2 kHz on a
   soprano recorder) waves no longer stand in the bore, so harmonics above
   it are weak and the radiated spectrum rolls off. Hole size, spacing and
   chimney height set it. Benade showed this cut-off is the single biggest
   difference between, say, a baroque and a modern oboe. A voice block can
   move it, broadband and for every note, by adding its own lattice of small
   side branches.

### 1.3 What a cavity in the air path actually does

This is the part the project depends on, and the plain truth is that **a
cavity whose every dimension is small compared with the wavelength does
nothing but shift the pitch, whatever its shape.** The lowest note of a
soprano-sized instrument has a wavelength of roughly 60 cm; a 3 cm cavity is
acoustically a lump of extra compliance (a bit more air to squeeze), and a
sphere, a cube and a star of the same volume are indistinguishable. Shape
only matters once the cavity's dimensions approach a quarter wavelength of
the frequencies you want to affect. For harmonics at 2 to 5 kHz the
wavelengths are 7 to 17 cm, so cavities 2 to 8 cm long *with internal
structure* (a neck, a stub, a slot) begin to matter. So "arbitrary blob gives
a voice" is false; "tuned resonator placed deliberately gives a voice" is
true. The designs below are tuned resonators.

Two useful kinds, both well understood and both cheap to model in 1D:

- **A closed side-branch stub** (a dead-end tube of length L off the bore)
  presents a near-zero impedance at the junction at f = c/4L, 3c/4L, ...:
  an acoustic short circuit that reflects that frequency and removes it
  from the bore's standing wave. It is a notch. A stub tuned to the second
  harmonic of a note hollows that note; tuned to the third, it does
  something else.
- **A Helmholtz side branch** (a volume behind a neck) is the same notch
  with a lower frequency for a given size, and a sharper one.

Where the branch joins the bore matters as much as its tuning. A side branch
is a shunt, and a shunt acts where the acoustic pressure is large. In an open
pipe the window end is a pressure node for *every* mode, so a cavity right
behind the fipple barely touches the standing wave. One quarter of the way
down the bore the second mode has a pressure antinode and the fourth a node,
so a branch there bites the second harmonic and ignores the fourth. Tuning
plus position selects harmonics. This is exactly what a transfer-matrix
model computes well, and it is the generative-design knob.

Two more honest consequences:

- **A fixed resonator gives a formant, not a fixed harmonic recipe.** As the
  fingers change the pitch, the harmonics slide past the notch, so the
  "voice" changes across the scale. That is how vowels work: a fixed set of
  vocal-tract resonances applied to a source of varying pitch. The voices of
  this instrument will be vowel-like, each colouring the scale differently
  rather than giving one timbre on every note. A voice that *is* the same on
  every note needs a broadband mechanism: the lattice cut-off (lever 3) or
  changing the bore's mode structure (lever 2 applied along the whole bore,
  which also retunes the finger holes, so it is not a voice but a different
  instrument).
- **A cavity in series near the window can take over the jet.** If the
  volume behind the fipple has its own Helmholtz resonance with a strong
  enough peak, the jet locks to it instead of to the bore and the recorder
  becomes an ocarina: one note, finger holes nearly irrelevant. Or the added
  compliance kills the first peak and the note refuses to speak. So the
  voice block puts cavities **as side branches off the bore, closed off at
  the junction when not selected**, never as a series chamber the whole
  airflow passes through, and never right at the window.

### 1.4 What "voice" can realistically mean here

In order of confidence:

1. A **notch voice**: one tuned stub or Helmholtz branch, a formant-like
   colouring that varies across the scale. High confidence; this is phase 2.
2. A **dark voice**: a short lattice of several small branches lowering the
   cut-off, a duller sound on every note. Good confidence; a phase 2 variant
   if the first works.
3. A **drive voice**: a branch close enough to the window to change the
   mouth impedance the jet sees, shifting the odd/even balance or the
   overblowing threshold. Speculative; needs the 3D model or a jet model,
   and risks the ocarina failure. Phase 4 or 5.

The honest expectation for phase 2 is that a tuned stub produces a clearly
audible and clearly measurable change in one or two harmonics on the notes
whose harmonics fall near the notch, that a compact blob of the same volume
produces no spectral change at all (only a few cents of pitch), and that the
instrument keeps speaking. If the blob and the stub sound the same, the
physics above is wrong for this geometry and the plan changes.

---

## 2. Printability (fixed constraints)

PLA, tool 2, 0.4 mm nozzle, 0.2 mm layers, Edwin's E3D presets (supports on,
skirt). Bed 300 x 200 mm, 300 mm tall.

- Walls at least 1.2 mm (three 0.45 mm perimeters); bore walls 2.5 to 3 mm
  so the tenons and the labium wedge have meat.
- Bores print **vertically**, axis along z, so the bore is round and smooth
  and no support goes inside. A full soprano-length instrument (about
  320 to 340 mm) is taller than the bed, so it is at least two pieces with
  a tenon joint anyway, which phase 2 needs.
- The head prints with the socket end on the bed and the beak at the top:
  the beak's taper narrows upward (no overhang), the windway is a vertical
  slot (no overhang), the labium bevel narrows upward to the edge (no
  overhang), and the top edge of the window is a bridge of about 11 mm,
  which PLA spans. The labium edge itself is the only delicate feature: it
  is a 0.2 mm-stepped bevel meeting the bore wall, and it may want a pass
  with a knife.
- Overhangs under 45 degrees everywhere else; finger holes are radial
  through a vertical wall, so they print as horizontal holes, slightly
  faceted at 2 to 3 mm layer-to-diameter ratio but fine for 5 to 8 mm
  holes. Chimneys (raised hole rims) are avoided.
- Tenon joints: printed PLA on PLA, start at 0.2 mm diametral clearance
  (two `looseTol` from `StandardSizes.scad`), made airtight with a wrap of
  PTFE tape or a strip of paper, as a real recorder uses cork and grease.
- Each piece well under 300 mm tall with a brim; the body is a tall thin
  cylinder (about 20 mm across, 250 mm tall), so the brim matters.
- Edwin's profile has supports on. The window bridge may receive a sliver of
  support inside the bore; the first-layer and Blender pictures will show
  it, and a `-D` override or a support blocker in the scad removes it if so.

---

## 3. Phases and gates

### Phase 0: this plan
Deliverable: this file, the repository skeleton, a short `README.md` and
`CLAUDE.md`. Gate: the user reads the physics section and the phase list and
says "proceed", or changes them.

### Phase 1: the baseline fipple flute (`recorder_baseline`)

The reference instrument. Everything later keys off it, so it is as plain
as possible and parametric everywhere.

Design decisions proposed for the gate:

- **Scale: six holes, D major, tin-whistle fingering** (D5 = 587 Hz as the
  all-closed note, bore about 13 to 14 mm, labium-to-foot about 270 to
  280 mm). This is "recorder-style finger holes with a known scale" in its
  most forgiving form: a diatonic six-hole cylinder stays in tune on a
  straight bore, whereas the eight-hole baroque recorder scale depends on
  forked fingerings and a contracting bore to play in tune, and its second
  octave would be the first thing to go wrong on a cylinder. If the user
  wants the baroque C recorder layout instead, phase 1b adds a second body
  for the same head; the head and the joint are identical.
- **Two pieces**: a head (beak, windway, block, window, labium, socket;
  about 70 mm tall) and a body (tenon, six holes, open foot; about 260 mm).
  The same socket and tenon are reused by every later part, so the voice
  section of phase 2 drops in between them with no new joint design.
- **Hole positions from a 1D model**, not a table: `sim/bore1d.py`, a
  transfer-matrix model of a cylinder with open and closed tone holes
  (Benade/Keefe hole corrections, open-end and window end corrections,
  speed of sound at breath temperature). It places the six holes so the
  all-closed note and each successive hole give D E F# G A B C#, and it is
  the first piece of the simulation stack, so it is tested against the
  printed instrument before anything fancier is built on it.
- **Fipple**: windway 26 mm long, converging from about 1.8 mm to 1.1 mm
  high, 10.5 mm wide; cut-up 4.2 mm; labium bevel 20 degrees meeting the
  bore wall; labium edge offset so the jet centre line is about 0.3 mm
  below it. All parameters, so a second head with a different cut-up or
  windway exit is one `-D` away. A head alone is a 30-minute print, so
  fipple iteration is cheap and expected: plan on two or three heads.

Deliverables, in the parts folder as `recorder_baseline/`:
`recorder_baseline.scad` (both pieces standing on the bed 40 mm apart;
`which = "both" | "head" | "body"` selects for `-D`), the OpenSCAD previews
(above and below), the slice, the Blender build and first-layer pictures,
the estimate. In this repository: `sim/bore1d.py`, its small test (an open
cylinder's modes against the textbook formula), and `design/recorder_baseline.json`
with the hole positions it emitted.

Gate: the user sees both previews, the build pictures and the estimate.
Printing happens only through the `/part` skill on an explicit yes. The
phase is *accepted* when a printed instrument speaks on first blow, plays the
seven notes within about 30 cents of the model (phone tuner), and overblows
cleanly to the octave. Expect the first head to need a tweak; the acceptance
is for the second or third.

### Phase 2: one swappable voice section

A short joint (socket at the top, tenon at the bottom, same bore as the body)
that goes between head and body, printed in three versions:

- **A: straight control**, nothing but the joint. Establishes that the extra
  joint and length do not themselves change the sound (they will lower the
  pitch slightly; the model predicts by how much, and the body is retuned
  if needed, or the control's length is absorbed into the body).
- **B: tuned stub**, one closed side branch, length set by the 1D model to
  notch the second harmonic of the lowest note (around 1175 Hz, so a stub of
  about 70 mm, folded or coiled if needed), joined to the bore where the
  model says it bites hardest.
- **C: compact blob**, a bulge of the same volume as B's stub, spread round
  the bore so no dimension exceeds about 15 mm. The null hypothesis: the
  model says it shifts the pitch and changes nothing else.

Measurement: the phone records WAV files of each note on each section, same
breath pressure as near as the player can manage; `analysis/spectrum.py`
(numpy only, or scipy if the environment gets it) extracts the fundamental
and the first eight harmonic amplitudes and plots the three sections per
note side by side. A spectrogram app (Spectroid or similar) is the quick
look; the WAV analysis is the record. Pitch of every note is logged against
the model's prediction, which is also the calibration of the 1D model's end
corrections.

Gate: previews and estimates for the three sections before printing; the
measured spectra after. Phase 2 is a success if B differs from A by more
than about 6 dB in the targeted harmonic on the notes where the model
predicts it, C does not, and all three speak. If B and C look alike the
cavity is acoustically compact and the branch must be longer or the
junction moved; the plan is revised at this gate rather than pressing on
to a selector.

### Phase 3: the selector

A voice block with three or four branches off the bore and a mechanism that
opens exactly one of them at its junction while sealing the others. A
printed valve leaks, and a leak is a tone hole, so sealing is the whole
problem. Candidates, to pick at the gate with phase 2's experience in hand:

- **Rotary drum**: a cylinder across the bore with one port, turned by a
  thumb wheel with click stops; sealed with a smear of grease or a PTFE
  wrap, as a trumpet's rotary valve is. Most elegant; hardest to seal.
- **Slider plate**: a flat bar with one hole sliding in a slot across the
  row of junctions; easier to print accurately, flat seals better than
  round, finger-indexed by notches.
- **Finger ports**: each branch's junction is a hole in the bore wall that a
  finger covers to *close* it; covered means off, uncovered means the
  branch is on, but an uncovered junction also leaks to the outside, so each
  branch's far end must be the only opening. This needs a hand free of the
  pitch holes and is the least like the brief's "selects which cavity".

Deliverable: the chosen mechanism as a printable voice block with the phase
2 branches built in; the 1D model extended to a multi-branch junction; a
leak test (block the foot, blow, listen) before any acoustic measurement.
Gate: pictures, estimate, then measurements as in phase 2.

### Phase 4: the simulation stack

Three levels, in order of cost; each is validated against the printed
instrument before the next is trusted.

- **4a, 1D transfer matrix** (`sim/bore1d.py`, begun in phase 1). Cylinder
  and cone segments, tone holes, side branches (stub and Helmholtz),
  radiation at the foot and the window. Outputs the input impedance curve
  and its peaks, so pitch and the alignment of the harmonics with the
  peaks. Runs in milliseconds on the CPU, which makes it the engine of the
  generative loop: an optimiser over branch length, neck diameter and
  junction position to hit a target pattern of peak alignments (a target
  "voice"). numpy only; scipy for the optimiser if a `digitalsynth` conda
  env is made (proposed, not yet created; the printagent env is Edwin's and
  stays as it is).
- **4b, 3D passive acoustics of the voice block.** Where the 1D model's
  assumptions break: junctions whose width is not small compared with the
  wavelength, folded stubs, the real shape of the branches. A finite-
  difference time-domain solver of the linear acoustic equations in numpy
  (or a frequency-domain Helmholtz solve with scikit-fem) on a voxelised
  export of the OpenSCAD geometry; impulse at the window, pressure recorded
  at the foot and inside, Fourier transform gives the transfer function and
  the impedance peaks to compare with 4a. At 1 mm resolution over a
  30 x 30 x 100 mm block that is about 10^5 cells and a few hundred
  thousand time steps: minutes on this machine's CPU. **This does not need
  a GPU.** Saying otherwise would be dressing up the project.
- **4c, the jet** (optional, the only piece that earns a GPU). Timbre lever
  1 lives in the jet-labium interaction, which is compressible, turbulent,
  and coupled to the bore. A 2D lattice-Boltzmann or compressible
  Navier-Stokes simulation of the windway, window and labium with the bore
  as a 1D boundary condition is the established approach (it is how the
  literature on flue instruments is done) and is a GPU job: a 2D domain of
  a few million cells for a few hundred thousand steps. Indicative Runpod
  cost, to be confirmed with a live catalogue read at the gate and never
  provisioned without the user's explicit yes in the conversation: a single
  RTX 4090 or A40 pod runs at roughly $0.35 to $0.80 per hour; a working
  session of 20 to 30 hours over the phase would be of the order of $10 to
  $25. The run itself is long enough that the pod should be stopped between
  sessions and the state kept on a small network volume.

Gate after each level: a figure comparing the model's predicted peaks with
the measured pitches and spectra of the printed parts, with the disagreement
stated in cents and decibels.

### Phase 5: generative design proper (stretch)

Pick target voices (for instance "hollow": second harmonic down 12 dB;
"nasal": third and fifth up relative to the rest; "dark": everything above
2 kHz down), have the 4a optimiser propose branch geometries, check them in
4b, print a voice block, measure, feed the error back into the models' end
corrections, and iterate. The loop closing once, with a measured spectrum
that matches a chosen target within a few dB, is the project's result.

---

## 4. Repository and conventions

```
D:\Source\DigitalSynth\
  PLAN.md            this file; the gate log at the bottom is appended, not rewritten
  README.md          what it is and how to run things
  CLAUDE.md          rules for sessions working here
  sim/               bore1d.py and later solvers; tests next to the code
  analysis/          spectrum.py: WAV in, harmonic amplitudes and plots out
  design/            JSON the models emit for the scad files (hole positions, branch lengths)
  notes/             measurement logs, one Markdown file per printed part, dated
```

- Parts: `D:\OneDrive\work\Org\Forman\3DParts\<name>\<name>.scad`, parameters
  at the top with units in the names, `include <../StandardSizes.scad>` for
  fits and screw sizes, made with `/part`. No code in the parts folder; no
  STL or G-code in this repository. `.gitignore` enforces the second.
- Recordings (`.wav`) go in `notes/recordings/` and are committed only if
  small; the derived numbers go in the notes files.
- Python: numpy-first. If scipy, matplotlib or soundfile are wanted, a
  `digitalsynth` conda env is created (asked for at the phase 2 gate) and
  used with PATH prepended inline, as the house rules say.
- Commits only when the user asks. Nothing is printed without an explicit
  yes and `--timelapse`; every command sent to the printer is reported.

## 5. Risks and open questions

- The fipple may take several heads to speak well; budgeted, but it gates
  everything.
- PLA is hygroscopic and the windway is where breath condenses; a real
  recorder's block is cedar for this reason. Expect the sound to clog after
  a few minutes of play; a slightly larger windway exit tolerates it. Not a
  problem for measurements, worth knowing for performance.
- Printed tenons may be leaky or too tight; the clearance parameter exists
  to be changed after the first print.
- The notch voice varies across the scale by design (section 1.3). Whether
  the user finds that musical or wants the broadband "dark" voice instead
  is a taste question for the phase 2 gate.
- The 1D model's end correction at the window is the least certain number
  in it; phase 1's tuning measurement calibrates it.
- A Runpod GPU is not needed before 4c, and 4c is optional.

## 6. Gate log

- 2026-10-29: Phase 0 plan written; awaiting review.
- 2026-10-29: Phase 0 approved ("Proceed"). Phase 1 delivered for review:
  `sim/bore1d.py` (transfer matrix, 3 tests passing),
  `design/recorder_baseline.json`, and the two-piece
  `3DParts/recorder_baseline/recorder_baseline.scad` previewed, sliced
  (support off, see `notes/recorder_baseline.md`), rendered in Blender and
  estimated: 7 h 22 min and 53 g for both pieces, 1 h 39 min and 12 g for the
  head alone (`head_only/`). Awaiting review; nothing printed.
- 2026-10-29 (afternoon): the head is printing (first attempt refused:
  unhomed; second: Wi-Fi upload failed three times; third over USB started
  at 13:19 with the timelapse). Phase 2 designed on the user's word to push
  on: `sim/voice.py` (side branch and bulge on the 1D model, 7 tests pass),
  `design/voice_sections.json`, `3DParts/voice_sections/voice_sections.scad`
  (A control, B 4 mm stub tuned to the third harmonic of D5, C equal-volume
  bulge), sliced support-free: 5 h 41 min, 39 g for all three. The baseline
  body is shortened to 179.2 mm so the instrument is head + section + body;
  re-sliced at 5 h 40 min, 40 g for head and body. Model finding recorded in
  `notes/voice_sections.md`: even a compact lump of volume detunes the bore
  modes relative to each other, so C is the volume control and B minus C
  isolates the resonance. Awaiting review of the sections; not printed.
- 2026-10-29 15:01: the head printed (1 h 41 min, timelapse recorded, 5685
  status polls with no retry). A braced combined print of body + A + B + C
  (`3DParts/recorder_set/`, ten snap-off 45 degree struts, 10 h 08 min) is
  sliced as an alternative to body alone then sections. Awaiting the user's
  look at the head and the choice of next print.
- 2026-10-29 15:30: the first head hisses: the block face bridge sagged and
  the labium tip printed torn. Head v2 (separate block, 0.5 mm labium flat,
  no beak) sliced at 2 h 09 min. On the user's suggestion a single-reed
  mouthpiece (`reed_head/`, alto reed) is designed as a second head on the
  same socket, with `sim/reed.py` for the reed-driven scale. Awaiting the
  user's photos and the choice of next print.
- 2026-10-29 16:25: `recorder_set` (body, head v2 + block, reed mouthpiece,
  sections A, B, C, twenty struts; 15 h 34 min, 105.5 g) started on the
  user's yes: Edwin homed the printer (G28), pictured the bed, uploaded
  41 MB over USB in 3.6 min and sent M32, with the timelapse. Due about
  08:00 on 2026-10-30.
- 2026-10-30 07:53: the whole set printed (15 h 28 min). The joints are
  too tight to assemble (0.2 mm clearance plus elephant foot at the socket
  mouths); `fit_test/` with six clearances and a tapered tenon is ready to
  print (2 h 12 min). The user asked how the pieces go together; an
  exploded view is in `recorder_set/assembly_exploded.png`.
- 2026-10-30 13:06: `fit_test` printed (2 h 12 min, 113 frames, no retries).
  The first recording (`recorder_set/IMG_7584.MOV`) analysed with the new
  `analysis/spectrum.py`: the v2 fipple speaks with clean tones, but the
  take is all upper register (1.2 to 2 kHz); a soft-breath, named-fingering
  take with section A in is the next measurement. Awaiting the fit results.
- 2026-10-30 17:30: Phase 2 pass criterion met on the first recording round:
  harmonic 3 of D5 is 20 dB lower on the Stub than on the Bulge (criterion
  6 dB), and the Stub changes the overblown mode from the twelfth to the
  octave. Model calibrated from the scale: mouth correction 27 mm, printed
  holes 1.1 mm undersize (notes/recorder_baseline.md, design/calibration.json).
  Pitch differences between sections are within breath spread; not resolved.
- 2026-10-30 18:20: design round 2 from the calibration: body v3 (258.6 mm,
  holes drawn 1.1 mm oversize) and head v3 (cut-up 5.5) sliced together in
  recorder_set/body_head_v3 (6:08, 42.9 g); awaiting the print decision.
- 2026-10-31: picardo simulator brief v2 (`notes/picardo_simulator_brief_v2.md`),
  steps 1 and 2 delivered for review; stopped before step 3 as the brief
  says. Research: `notes/lyrebird.md` (three pairs of syringeal muscles
  confirmed, "seven in most oscines" corrected to four, or four to nine by
  modern counts) and `notes/mechanism_catalogue.md` (M/S/X grades, with
  push-backs on the Tesla valve, strand lock-in, sympathetic strands and the
  "ring modulator"). `synth/`: modular time-domain framework (per-sample
  Thevenin one-ports, reflection-function bores from the 1D model,
  jet-drive source, two-monopole radiation), CLI `python -m synth render`,
  9 unit tests passing (16 with `sim/`). Validation on the v2 recordings
  (`python -m synth.validate`, `synth/out/validation_D5_v2.png`): Straight
  fitted to 2.1 dB rms, but Stub and Bulge predicted 12 to 16 dB too dark
  at H2 to H4 and the register change reproduced only for the Stub;
  decision 4 NOT met, robustly across the jet constants. Diagnosis and
  next steps in `notes/synth.md`. On the owner's word that v3 plays much
  better, the validation is head-aware and will be rerun on the v3
  recordings; a v3 prediction made before the recording is in
  `synth/out/prediction_D5_v3.*`. Nothing committed, printed, downloaded
  or rented.
- 2026-11-01: v3 recorded (head+voices, Straight, Stub, Bulge, Straight
  again; `3DParts/recorder_set/V3_*.MOV`, WAVs beside them). v3 sounds far
  richer than v2 (D5 H2 within 4 dB of H1), the Stub's H3 notch is plain
  (13 to 18 dB), the Stub overblows to D7 and never the twelfth. v3 is in
  tune as built (17 cents rms; mouth correction refits to 25.5 mm,
  `design/calibration_v3.json`, `analysis/calibrate_v3.py`). The
  pre-registered v2-fitted prediction for v3 failed (8 to 34 dB too dark).
  Refitted on the two v3 Straight videos: Straight 2.9 dB rms, but Stub and
  Bulge predicted 7 to 23 dB off at H2 to H4 with constant or low-pass jet
  gain; decision 4 still NOT met. A direct test rejected the jet-feedback
  explanation; the robust disagreement is that inserting either section
  lowers the model's even harmonics while the recordings raise them. Next
  candidates in `notes/synth.md`: measure blowing pressure (water
  manometer), and a nonlinear junction loss at the section. Design
  principle from the owner recorded in `notes/mechanism_catalogue.md`: one
  material plus player skill first; other simple materials allowed; no
  electronics. Nothing committed, printed, downloaded or rented.
- 2026-11-01 (later): junction loss tested and ruled out (physical
  coefficients change nothing; 100 times moves the Stub's notch but not
  H2). On the owner's request the catalogue became modules with a
  listening gallery: reed, lips, free reed (PLA and brass), Aeolian
  strands, noise port, jet on a Helmholtz cavity, twin flues, film port,
  feedback tube (with and without a Tesla-like entrance), free reed in the
  bore wall, reed cross fingerings (`synth/sources.py`, `branches.py`,
  `junction.py`, `gallery.py`; 25 tests passing). Fourteen WAVs in
  `synth/out/gallery/`, private listening page
  https://claude.ai/artifact/QWnwSo3ZaQ21X4WexLvm7u . Findings in
  `notes/synth.md`: lips are the surest new voice; a PLA free reed is
  marginal; a free reed in the bore wall kills the jet; strands and slits
  are about 20 dB down; Tesla rectification inaudible; a feedback tube
  makes a jet multiphonic. Decision 4 still unmet; nothing committed,
  printed, downloaded or rented.
- 2026-11-01 (evening): test print 1 designed and predicted before
  printing (`synth/testprint.py`, `design/testprint.json`,
  `synth/out/testprint/predictions.md`). Two cup mouthpieces and section D
  (section A with a 4 mm side port into a socket for a pinched silicone
  tube, plus a plug) on one plate, all on the v3 joint.
  - The lip model was corrected: the lips' swept flow had the wrong sign
    and pumped energy in. Lips are now a sideways valve whose mass falls
    as they tighten. The gallery's lips clip was re-rendered; the
    published page still has the old one.
  - Predictions for the cups: the first register bends continuously up to
    the first peak (321 Hz on the D fingering); modes 2 and 3 are slots
    (about 950 and 1550 Hz).
  - Predictions for section D: D5 flattens up to 50 cents for tubes up to
    110 mm, breaks or weakens about 20 dB between 130 and 160 mm (the
    multiphonic zone, X), and sits 30 to 70 cents sharp from 180 to
    240 mm.
  - The windway feedback half needs a head with a port and is deferred.
  - 25 tests pass. Nothing committed, printed, downloaded or rented. The
    parts design is for a session in Edwin with `/part`; printing waits
    for the owner's yes.
- 2026-11-08: a web component for DigitalSynth (staying one repository,
  private for now). `web/build.py` writes a static site to `docs/` (1.8 MB:
  home, Sound Lab, validation on v3, test print 1 with its predictions and
  MP3s); private preview https://claude.ai/artifact/Hroey6RAtmR29RD9dRjXmm .
  On the way the gallery's lips clip moved to the small cup of test print 1
  (with the corrected lips the plain 15 mm mouthpiece sustained only one
  mode), and the gallery's feedback-tube text now says the multiphonic is
  the jet model's guess. No GitHub repository exists yet (none found under
  cjforman); Pages needs one, public or a paid plan. Test print 1 was
  printed on 2026-11-02; the fits need rework (parts session) before the
  recordings. 25 tests pass; nothing committed or pushed.
- 2026-11-23: the site became the Picardo site, for
  cjforman.github.io/Picardo. `web/build.py` now writes a home page
  (concept, progress, a seven-item to-do list), `results.html` and
  `simulators.html` beside the Sound Lab, validation and test print 1
  pages (2.4 MB). Decision: publish from a site-only repository so this
  one stays private: `docs/` is split to a local `gh-pages` branch with
  `git subtree` and pushed to `cjforman/Picardo` (`web/publish.md`).
  Renderings of film and TV tunes stay off the public site; the demo tune
  is Beethoven. Committed 1b36d6b; not pushed: the GitHub repository does
  not exist yet and has to be created by the owner (no gh CLI, browser
  pane not signed in).
- 2026-11-23 (later): published. The owner created `cjforman/picardo`
  (lower case); the `gh-pages` branch (0f70b34) was pushed and GitHub
  Pages enabled itself. Live at https://cjforman.github.io/picardo/ ; the
  address is case-sensitive, so /Picardo/ is a 404 unless the repository
  is renamed.
- 2026-11-28: the project became Picardo with two homes (owner decision):
  the repository `D:\Source\Picardo` (a clone of DigitalSynth at ca16f12,
  origin `cjforman/picardo`, only `gh-pages` pushed) and the data folder
  `D:\OneDrive\work\Org\Forman\projects\Active\Picardo\`. The 11 videos,
  their WAVs, 8 analysis figures and `model_tunes/` (38 files, 2.87 GB)
  were moved out of `3DParts\recorder_set\` into the data folder and
  verified against a manifest; the 60 rendered WAVs that git ignores were
  copied from the old checkout into the data folder (`renders/`) and into
  this checkout. Paths updated (`synth/measure.py`, the v3 jet fits,
  `web/publish.md`, `.claude/launch.json`, CLAUDE.md, README); the site
  rebuilds identically and the synth tests pass from here. The parts
  folder now holds only print-job files for this project. A hobby
  project, not peer-reviewed work. The old `D:\Source\DigitalSynth`
  checkout is redundant and was left untouched.
