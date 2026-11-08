# recorder_baseline: the phase 1 instrument

Job folder: `D:\OneDrive\work\Org\Forman\3DParts\recorder_baseline\`.
Source: `recorder_baseline.scad` there; numbers from `sim/bore1d.py`
(`design/recorder_baseline.json`).

## Design (2026-10-29)

Six-hole fipple flute in D, tin-whistle fingering, two pieces.

| item | value |
|---|---|
| bore | 13.5 mm |
| body wall / outer | 2.75 mm / 19 mm |
| head outer | 22 mm |
| labium edge to foot | 263.2 mm |
| body length (tenon included) | 251.2 mm |
| head length | 56.2 mm |
| tenon / socket | 16.4 mm x 14 mm into 16.6 mm x 14.5 mm (0.2 mm diametral clearance) |
| windway | 26 mm long, 10.5 mm wide, 1.8 mm at the mouth tapering to 1.1 mm at the exit |
| window (cut-up) | 4.2 mm |
| labium | 20 degree bevel, edge 0.4 mm above the windway floor |
| mouth end correction used | 22 mm (the model's one guessed number) |

Holes, from the labium edge (diameter): 115.9 (6), 137.0 (7), 158.5 (7.5),
178.1 (5), 195.8 (8.5), 221.8 (8) mm. Hole 4 (G) is small and hole 5 (F#)
large to spread the F#/G semitone pair to 17.7 mm.

Model predictions: every first-register note on target by construction;
second register with the same fingerings D +14, E +4, F# 0, G -3, A -8,
B -17, C# -53 cents from the octave (the player's harder blowing raises
these; the top C# normally takes a different fingering on a whistle).

## Printing

- Both pieces stand on the bed, bore vertical; head socket-down, body
  foot-down. Brim on; the body is 251 mm tall on a 19 mm footprint.
- **Slice with support off**: `recorder_baseline.nosupport.ini` in the job
  folder, passed after Edwin's own profiles:
  `python part.py slice recorder_baseline --ini <job>/recorder_baseline.T2.printer.ini --ini profiles/print.ini --ini profiles/filament.ini --ini <job>/recorder_baseline.nosupport.ini`.
  With support on, the slicer grows a column inside the bore up to the
  block face, against the labium. With it off, the block face bridges the
  bore wall to wall (13.5 mm at most, 4.6 mm at the windway floor edge) and
  the window roof bridges 10.5 mm. A sloped block face was tried and
  rejected: at 55 degrees it climbs into the beak and breaks through.
- Estimates (body shortened to 179.2 mm for the voice section): head and body
  5 h 40 min, 40.3 g; head alone 1 h 39 min, 11.5 g; body alone (`body_only/`)
  3 h 59 min, 28.9 g
  Print the head alone first; fipple iteration is cheap.
- 2026-10-29 13:19 to 15:01: head printed, 1 h 41 min, timelapse of 285 frames in
  `head_only/timelapse/` (USB upload; Wi-Fi failed three times; the
  first attempt was refused unhomed).

## Acceptance (to do once printed)

1. Remove the brim; check the windway slot is open end to end (a strip of
   paper should pass), the labium edge is clean (a knife pass if a layer
   seam sits on it), the block face bridge has not sagged into the window.
2. Push the tenon in; if it leaks, wrap PTFE tape; if it will not go, note
   by how much and raise `tenon_clearance_mm`.
3. Blow gently with all holes closed: it should speak at once, around D5.
   Record each note (all closed, then open from the foot up) with a phone
   tuner at a steady soft breath; log cents from D5 E5 F#5 G5 A5 B5 C#6.
   Then overblow each: log the octave's cents.
4. A uniform offset across all notes is the mouth correction: adjust
   `--mouth-corr` in `bore1d.py` until the model matches, note the value
   here. Interval errors between notes are hole corrections; note them.
5. Record a WAV of a sustained D5 and A5 for the phase 2 baseline spectra.

## Log

- 2026-10-29: designed, previewed, sliced, estimated. Not printed.

## First head, played (2026-10-29, 15:30)

Paper passes the windway; no note, only hiss. Two defects, both printing
defects, not voicing: the bridged block face sagged into the window at the
windway exit, and the sharp 20 degree labium tip printed torn (the last
1.2 mm of the wedge is thinner than one extrusion). Photos to follow from
the user.

### Head v2 (`head_v2/`, head + block, 2 h 09 min, 14.7 g)

- **Separate block**, as a real recorder: the head's cavity above the
  windway exit is 14.0 mm, stepping to the 13.5 mm bore at the exit, so the
  block (13.85 mm, flat at the windway floor height, 3 mm handle) pushes in
  from the mouth and stops on the step with its bed-printed face at the
  exit. No bridge anywhere in the head. Windway height is now a block
  reprint (15 min) or a sanding of the block's flat.
- **Labium tip flat 0.5 mm** (one extrusion): a tin whistle's edge is its
  0.4 mm tube wall, so this is not a compromise.
- **No beak**: the cavity needs the full wall at the mouth; the mouth is a
  plain 22 mm tube end. A slip-on beak can come later.
- Wrap the block with a turn of PTFE tape if it is loose; sand its flat if
  it is tight.

### Alternatives raised by the user

- Panpipe or quena notch (edge-blown): dodges the fipple but puts the jet
  in the player's lips, so the excitation varies between takes. Kept as
  plan B; the fipple is the measurement instrument for phase 2.
- Single reed (saxophone reeds available): built as `reed_head/`, a second
  head on the same socket. See `notes/reed_head.md`.

## The whole set, printed (2026-10-29 16:25 to 2026-10-30 07:53)

`recorder_set` (body, head v2 + block, reed mouthpiece, A, B, C, twenty
struts) printed in 15 h 28 min with one status retry and a 901-frame
timelapse. All pieces came off. **The joints do not go together**: 0.2 mm
diametral clearance is too tight for printed PLA (holes print small), and
every socket mouth was on the bed, where the 0.35 mm first layer squeezes
outward with no elephant-foot compensation in Edwin's profile.

Fix in progress: `3DParts/fit_test/` prints six socket rings at 0.2 to
0.8 mm clearance (labelled with ten times the clearance) with 0.5 mm
chamfered mouths, and two tenon plugs, straight and tapered 0.3 mm at the
tip (the user's suggestion: a conical tenon wedges to its own fit). 2 h
12 min. The clearance that gives a firm hand push-fit goes into
`tenon_clearance_mm` in all three part files, with the mouth chamfer; if
the taper wins, the tenons become conical. Until then the printed joints
can be eased with a half-round file or by sanding the tenons.

## First recording (2026-10-30, `recorder_set/IMG_7584.MOV`, 35 s)

Head v2 with its block, first alone, then on the body (the voice sections
were not yet eased to fit, so presumably head straight onto the body: the
air column is then 72 mm shorter than designed and the all-closed note
would sit near G5 rather than D5). Audio extracted with ffmpeg
(`IMG_7584.wav`), analysed with `analysis/spectrum.py`
(`IMG_7584_spectrogram.png`, `IMG_7584_spectra.png`).

- **It speaks.** The head alone whistles a clean tone at about 3.44 kHz.
  On the body every sustained sound is a clean, nearly pure tone:
  harmonics 15 to 30 dB below the fundamental, 4th and above 30 to 60 dB
  down. A flute-like baseline for the sections to colour.
- **All the notes on the body are high**: fundamentals between about 1.2
  and 2.0 kHz (1247, 1445, 1630, 1860, 1960, 2200 Hz), none below 1.1 kHz.
  Without the section the first register should run from about 800 Hz; so
  the recording is the second register throughout, i.e. the breath is too
  strong for the first register, or the first register is weak. Next: the
  softest breath that speaks, all holes closed, and the section in place.
- The head alone at 3.44 kHz against 3.9 kHz from the model without the
  socket: not a calibration, the socket cavity dominates such a short tube.
- Pitch tracker note: the harmonic-product estimate halves on frames where
  the 2nd harmonic is strong; the spectra plot shows the true peaks.

### Fit test result (2026-10-30 13:30)

Rings labelled 2 to 8 = 0.2 to 0.8 mm diametral clearance on a 16.4 mm
tenon, chamfered mouths; plug 0 straight, plug 3 tapered 0.3 mm at the tip.

| plug | ring 2 | ring 3 | ring 4 | rings 5, 6, 8 |
|---|---|---|---|---|
| 0 straight | will not enter | enters with persuasion, not fully | firm push, all the way | loose |
| 3 tapered | all the way, rotates freely, snug | loose | loose | loose |

So a straight tenon needs 0.4 mm; a tapered tenon seats at 0.2 mm at its
base and the user thinks 0.1 would be better still. **Decision: conical
tenons**, socket unchanged at 16.6 mm, tenon 16.45 mm at the base (0.15 mm
clearance, between rings 1 and 2) tapering 0.3 mm to 16.15 mm at the tip;
0.5 mm chamfer at every socket mouth against the first-layer lip. Applied
to recorder_baseline (body tenon, head socket), voice_sections (tenon and
socket) and reed_head (socket). The printed sockets are all 16.6 mm and
stay; only parts with tenons (body, A, B, C) need reprinting, or their
tenons can be sanded to a taper by hand meanwhile.

## Calibration from the first scale (2026-10-30, `analysis/calibrate.py`)

Measured first-register pitches on head + Straight + body, mean of two
takes (E5 excluded: both takes flipped to E6): D5 577, F#5 727, G5 765,
A5 843, B5 942, C#6 1050 Hz. As designed the model is 31 cents sharp of
the all-closed note and 75 to 95 cents sharp of the upper notes (rms 65
cents): the printed flute is flat, more so as holes open.

Grid fit of the two guessed parameters: **mouth correction 27 mm** (was
22) and **holes 1.1 mm under nominal diameter** (printed holes come out
small, as the tenon fit test also found), rms 13 cents, residuals within
+-21 cents, which is the take-to-take breath spread. Either parameter
alone leaves 18 to 20 cents rms; the two are separable because the mouth
correction flattens every note by a similar length while small holes
flatten only the open-hole notes. `design/calibration.json` holds the fit.

Check on an instrument that was not fitted: head + body with no section
(`Head_holes.MOV`, 72 mm shorter, holes 72 mm nearer the labium). The
calibrated model lands within 20 cents on the first five fingerings (the
sixth take is ambiguous). So the calibration transfers.

Next design round: regenerate the hole positions with mouth_corr 27 and
the holes drawn 1.1 mm oversize in the SCAD (or reamed), and recheck the
E5 flip (cut-up or hole 6).

## Tuning the printed body by drilling (2026-10-30, `analysis/drill_plan.py`)

The owner wants to avoid reprinting the finger holes. With the positions
fixed and the calibrated model, two plans (`design/drill_plan.json`):

- **Plan A, keep the foot.** Take the printed all-closed D5 (577 Hz, which
  is A4 = 432) as the reference and drill each hole until the scale is in
  tune with it: hole 1 to 6.4 mm, 2 to 7.5, 3 to 7.9, 4 to 5.2, 5 to 8.8,
  6 to 8.1, each 1.2 to 1.6 mm over what it plays as now. Model residual
  under 2 cents.
- **Plan B, A4 = 440.** Cut 3.6 mm off the foot, then drill to 7.4, 8.9,
  9.7, 6.6, 11.5, 11.0 mm. The upper holes become enormous because the
  27 mm mouth correction has to be paid for by venting: not recommended.

Plan A is the one to do. The drill sizes assume the 1.1 mm fitted offset
is real shrink of the printed holes, so a drilled hole plays at its drilled
diameter; if part of the offset is model error the holes want less. So
drill from the foot up in 0.5 mm steps (with the holes above closed),
checking each note against the all-closed D with a tuner, and stop when
the interval is right. Drilling only sharpens.

## The low register wants a longer cut-up (2026-10-30)

The first register only speaks at the softest breath. The register a jet
flute plays in is set by the jet's transit time across the window against
the period: the first register holds while the jet velocity is below
about a fixed multiple of cut-up times frequency, and blowing pressure
goes as velocity squared. So the pressure at which the note flips to the
octave grows as the square of the cut-up. The head's cut-up is 4.2 mm
with a 1.1 mm windway exit (ratio 3.8); recorders sit at 4 to 5 and
whistles with a strong low register at 5 to 6. Head v3
(`3DParts/recorder_baseline/head_v3/`): cut-up 5.5 mm (flip pressure 1.7
times higher, lower notes fuller and a touch breathier, a hair flatter),
windway exit 1.0 mm; sand a small chamfer on the block's exit edge, which
recorder voicers cut to quieten the jet. The body is untouched.

## v3: body and head reprinted together (2026-10-30, `3DParts/recorder_set/body_head_v3/`)

The owner chose a reprint over drilling. `design/recorder_v3.json` is the
design rerun with the 27 mm mouth correction: labium to foot 258.6 mm
(was 263.2), holes at 112.0, 132.9, 154.2, 173.8, 191.4, 217.3 mm from
the labium with the same acoustic diameters (6, 7, 7.5, 5, 8.5, 8), drawn
1.1 mm oversize (`hole_print_offset_mm`). Body 174.6 mm. The head is v3:
cut-up 5.5 mm, windway exit 1.0 mm, 57.5 mm tall. Both are the new
defaults of `recorder_baseline.scad`; the sections are unchanged.

Printed as one job from `recorder_set.scad` with
`-D include_sections=false -D include_reed=false`: body at the origin,
head at +x braced to it by two struts (landing at 33.5 and 50 mm, clear
of holes 6 and 5), block loose. Support off. 6 h 08 min, 42.9 g, 175 mm
tall. The body is braced only to 50 mm this time (the set print braced it
to 67 mm); it printed clean in the set, and the profile adds a brim.

Caveats: the longer cut-up moves the mouth correction a little (the
window is 1.3 mm longer), so expect the scale a few cents off and
recalibrate from the next scale; the 1.1 mm offset blends real hole
shrink with model error, so hole 4 (6.1 mm drawn) may want a touch of
reaming if F#5 lands flat.

**Printed** 2026-10-30 23:24 to 2026-10-31 05:33 (6 h 09 min, as estimated).
The first attempt was refused by Edwin's park check (the Duet still had
the unguarded tool-change macros); with the owner's yes the eight guarded
tfree/tpre macros were uploaded to 0:/sys and verified, then the print ran
clean: two Wi-Fi status retries in six hours, struts bridged, all finger
holes open. At the end the guarded T-1 left the bed 10 mm below the part
(z 184.95) instead of raising it to 65 mm: the 175 mm body survived its
own park. Timelapse in `body_head_v3/timelapse/`.

## v3 fitted (2026-10-31)

Head v3, Straight and body v3 fit together well on the 0.15 / 0.3 conical
tenons.  The block did not: a straight 13.85 mm plug in the 14.0 mm cavity
(0.15 mm clearance, never updated after the 2026-10-30 fit test, which found
a straight tenon needs 0.4) wedged half way.  Short of the ledge the jet flew
free across the open cavity and the head only hissed; hammered home to the
ledge it speaks, and the first register is much easier to control than v2's
(cut-up 5.5 mm, exit 1.0 mm, as designed).  So the hiss was the block, not
the voicing.

`block()` in recorder_baseline.scad now follows the tenon recipe: conical
(0.15 under the cavity at the handle, 0.3 narrower at the face), face edge
chamfered 0.5 against the first-layer lip, and a 16 mm flange on the handle
that lands on the mouth end when the face reaches the ledge, so the stop no
longer relies on the 0.25 mm step.  Not printed: the hammered block is in and
working.  To get a block out, tap it toward the mouth with a 12 mm dowel up
the bore from the socket end.

Design note for a later head: the windway is 10.5 mm wide but the block's
flat is only a 5.5 mm chord (floor 0.4 mm below the bore line), so for 2.8 to
3.3 mm either side of centre the windway floor is a sub-extrusion sliver of
wall opening onto the block clearance gap.  A deeper flat (floor about 2.2 mm
below the bore line) or a narrower windway would close it.
