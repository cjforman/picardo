# voice_sections: the phase 2 experiment

Job folder: `D:\OneDrive\work\Org\Forman\3DParts\voice_sections\`.
Source: `voice_sections.scad` there; numbers from `sim/voice.py`
(`design/voice_sections.json`).

## What the model said before anything was built (2026-10-29)

The first sizing (8 mm stub, 7 mm neck, 2.25 cm³) was a lesson. A stub or
an equal-volume bulge that size detunes the upper notes by 100 to 200 cents,
because on the top note the air column is only 150 mm of effective length
and a 2 cm³ lump is a tenth of it. Rayleigh's rule does the rest: the lump
shifts each mode by an amount set by that mode's pressure at the lump, so
the modes move relative to one another and the bulge is *not* timbre
neutral. The plan's section 1.3 was right that a compact cavity's shape is
irrelevant, and wrong to imply its volume is harmless.

Two consequences, both now in the design:

1. **Thin stubs.** In the 1D model the notch depth at the stub's resonance
   is the same for 4, 5, 6 and 8 mm stubs (about -19 dB at the third
   harmonic of D5); only the detuning grows with the volume. So B is a 4 mm
   stub: 0.59 cm³, D5 -9 cents, C#6 -57 cents.
2. **The experiment is three-way.** A versus C measures what a lump of
   volume does (mode detuning); C versus B measures what the resonance adds
   on top (the notch). Both B and C sit at the same place and hold the same
   air.

## Design

| item | value |
|---|---|
| section bore length | 72 mm (body shortened to 179.2 mm to compensate) |
| joint | tenon 16.4 x 14 on top, socket 16.6 x 14.5 below, as the baseline |
| B stub | 4 mm bore, 45.0 mm from the neck axis to its floor, parallel to the bore on the -x side, closed, carried on a rib from the bed |
| B neck | 4 mm radial hole through a 2 mm shared wall, 8 mm below the top shoulder (34 mm from the labium) |
| B tuning | 1762 Hz, the third harmonic of D5 |
| C bulge | bore 17 mm for 5.4 mm with 1.75 mm 45 degree cones, centred at the neck height, 0.59 cm³ like B |

Model predictions (B relative to A, C relative to A):

| note | f1 shift B / C (cents) | harmonic support change B / C (dB), harmonics 1..6 |
|---|---|---|
| D5 | -9 / +3 | 0/+1, 0/+2, **-19**/+6, -4/+1, -4/-6, 0/-3 |
| E5 | -13 / +1 | 0/+1, -8/-4, **-18**/-6, +4/-2, +1/-1, +1/-2 |
| F#5 | -18 / -3 | 0/+1, -13/-6, -2/-4, +4/+2, -7/-5, +3/+3 |
| G5 | -21 / -6 | 0/+1, -16/-6, +7/-2, -8/-10, +3/+2, +1/0 |
| A5 | -29 / -12 | 0/+1, **-24**/-6, -8/-8, +2/-1, -4/-1, +1/+2 |
| B5 | -41 / -21 | 0/+1, -20/-3, +6/+1, -16/-9, +4/+1, +2/+1 |
| C#6 | -57 / -31 | -1/+1, 0/+1, -10/-16, +6/0, +3/+3, +3/+1 |

The notch sits at 1762 Hz and the harmonics slide past it as the pitch
rises: it takes the third harmonic on D and E, the second on A and B. That
is the vowel-like voice the plan predicted. The second register with B is
badly disturbed where its notes approach 1762 Hz (overblown A5 lands on
the notch); that is a prediction to test, not a defect to fix.

## Printing

Three sections standing socket-down on the bed, 36 mm apart, support off
(`voice_sections.nosupport.ini`, same override as the baseline). The stub
is a 4 mm vertical hole in a rib that runs from the bed, its ceiling a 4 mm
bridge at the neck's top edge; the neck is a horizontal 4 mm hole. The
bulge's cones are 45 degrees inside and out. Estimate: 5 h 41 min, 38.8 g
for all three; a `-D which="B"` slice would be about a third of that.

## Names (2026-10-30)

The sections keep their letters in the code and the file names; in speech
and in the log they are:

| letter | name     | what it is                                                  |
|--------|----------|-------------------------------------------------------------|
| A      | Straight | plain bore, the control                                     |
| B      | Stub     | closed 4 mm quarter-wave side branch, a notch near 1.76 kHz |
| C      | Bulge    | the bore widened to 17 mm over 5.4 mm, the same air volume  |

"Flue" was considered for B and rejected: the flue is the windway of the
head itself, and B is a stub (a stopped side pipe), which also says what
it does.

## Recording protocol (2026-10-30, first instrument working after filing the tenons)

One video per configuration, each starting with the configuration spoken
aloud ("head alone", "straight", "stub", "bulge", "reed head alone", ...):

1. Fipple head alone (head + block, nothing below).
2. Reed head alone.
3. Head + Straight + body: the baseline.
4. Head + Stub + body.
5. Head + Bulge + body.
6. If the reed speaks: reed head + Straight + body, and the other two.

Within a video, the same sequence every time so the analysis can line the
takes up frame for frame:

- Say the fingering, pause half a second, then play the note **sustained
  for about 2 s** at the softest breath that gives a steady tone, then at
  least half a second of silence. Not staccato: the spectrum needs a steady
  tone of at least a second to average, and the first 100 ms of a note is
  the attack, which is interesting but is a different measurement.
- Notes in order: all six holes closed (D), then open from the foot one
  hole at a time (E, F#, G, A, B), then bottom hole only closed / all open
  (C#), then all closed again overblown to the octave (D').
- Then a **long D**, all closed, 5 s, as even as possible: the timbre
  reference for the A/B/C comparison.
- Then a **crescendo on D**, all closed, from nothing to as hard as it will
  take over about 4 s: this shows where the register flips and how the
  harmonics grow with breath.
- Repeat the whole sequence once (two takes per configuration).

Keep fixed between videos: the phone's position relative to the window
(about 40 cm, off to the side so the breath does not hit it), the room,
the breath cue (softest steady tone). Breath pressure is the variable
hardest to hold equal across sections, so the crescendo and the two takes
give a check on it. Phone video audio (48 kHz AAC) is fine; the WAV is
extracted with ffmpeg as before and read by `analysis/spectrum.py`
(`--segments` lists the sustained notes; `--spectra` compares windows).

## Log

- 2026-10-29: designed, previewed, sliced, estimated. Not printed.
- 2026-10-30: printed in the whole set; tenons filed to fit; the flute plays.
  Named Straight / Stub / Bulge; recording protocol above.

## Combined print of the whole instrument (`3DParts/recorder_set/`, 2026-10-29)

`recorder_set.scad` uses body() from the baseline and section_A/B/C() and
stands all four on the bed in a cross (A at +y, B at -y, C at -x, away from
the body's holes), braced by ten sacrificial 45 degree struts: tapered bars,
2.2 mm in the middle, 1.2 mm necks at the pipe walls, two per gap with
opposite slopes between the body and each section (z 20 to 67) and across
the section diagonals (z 22 to 56), clear of the sockets and of C's bulge.
Snap them off with pliers and trim the nubs. At 15:40 head v2 and its
block joined the set (head at +x, window facing away, tied to the body at
33.5 and 50 mm between the finger holes and to A and B; block loose in the
corner): 16 struts, 12 h 33 min, 85.2 g. At 16:00 the reed mouthpiece joined
too (at +x -y, table outward, tied to B and the head below its beak): 20
struts, 15 h 34 min, 105.5 g, 116 x 116 x 179 mm on the bed. The alternative is the
body alone (3 h 59 min) then the three sections (5 h 41 min).

## Results of the first recording round (2026-10-30, `3DParts/recorder_set/*.MOV`)

Five videos, WAVs beside them, spectrograms `*_spectrogram.png`, the
long-D overlay `longD_sections_spectra.png` (`analysis/compare_sections.py`).

**The stub works, and it is audible in two ways.**

1. Harmonic 3 of the long all-closed D5 (about 1720 Hz), mean spectrum, dB
   re the fundamental: Straight -28, Stub -33 and -36 (two takes), Bulge
   -17. Stub against Bulge: about 20 dB, against the 6 dB pass criterion of
   the plan. Harmonics 2 and 4 are within a few dB across the three.
2. Overblowing the all-closed note: on Straight and on Bulge the flute jumps
   to the THIRD mode (1725 to 1770 Hz, A6, a twelfth); on Stub, whose notch
   sits on that mode, it jumps to the second (1150 Hz, D6, the octave). The
   notch removes the mode it was tuned to.

**Head + section alone** (`Head_voice_only.MOV`, Straight then Stub then
Bulge): 1357, 1275, 1307 to 1339 Hz; the model with the calibrated 27 mm
mouth correction says 1368, 1281, 1324. Within 30 cents, and the order of
the three is the model's order.

**Pitch between sections** on the full flute is not resolved by this round:
the two takes of one section differ by 20 to 30 cents (the louder take is
sharper), which is the size of the differences between sections. The upper
notes on Stub read 30 to 60 cents flatter than on Straight, the direction a
compliance below its resonance gives, but it needs a tuner-against-a-drone
measurement, not breath by ear.

**Register:** the first register now speaks on every note (the first video
of the day was all second register), at about -25 to -35 dBFS. E5 on
Straight flipped to E6 in both takes; it held on Stub and Bulge.

Calibration of the body from the Straight scale: notes/recorder_baseline.md.
