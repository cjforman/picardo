# reed_head: a single-reed mouthpiece on the recorder's socket

Job folder: `D:\OneDrive\work\Org\Forman\3DParts\reed_head\`. Model:
`sim/reed.py`.

## Why

The user has saxophone reeds. A reed is a different oscillator from a jet:
a pressure-controlled valve closing the bore, so the instrument plays near
the maxima of the bore's input impedance, about an octave below the whistle
on the same tube, with weak even harmonics, and it overblows a twelfth (the
clarinet). It is a second excitation for the same voice sections and body,
and a richer harmonic series for the sections to shape.

## What the model says (`python sim/reed.py`)

With the whistle body's holes and a 50 mm effective closed mouthpiece
length, the seven fingerings give C4 +43, D4 +24, E4 0, F4 -12, G4 -39,
G#4 +31, A#4 +2 cents, each overblowing at 2.99 times. The intervals are
wrong because the holes were placed for an open pipe; a reed body would
need its own hole positions (the model's design routine with the reed
condition, not yet written). For timbre measurements this does not matter.

## Design (alto reed by default; -D for soprano or tenor)

| item | value |
|---|---|
| body | 24 mm round, 95 mm socket end to tip, same socket as the head |
| table | flat at 8.0 mm from the axis (17.9 mm wide chord), from 23 mm above the socket end to the tip |
| window | 12 mm wide, 32 mm long, 45 degree arch under a 1.5 mm tip rail |
| facing | parabolic, 22 mm long, 1.7 mm tip opening |
| beak | plane over the last 40 mm, 5 mm thick at the tip |
| bore | 13.5 mm to 9 mm below the tip, 45 degree cone end |
| ligature | two 0.8 mm grooves 42 and 47 mm below the tip; string, rubber band or a sax ligature |

Prints tip up on the socket end, support off; the table and facing are
vertical walls with 0.2 mm layer lines: sand the table flat on 400 grit on
a plate before fitting the reed, as refacers do.

## To check when printed

Reed on, ligature at the grooves, tip of the reed level with the tip rail.
Blow as a clarinet, lower lip over the lower teeth: it should sound near
C4 with all holes closed. If it only squeaks, the tip opening is too large
for the reed's strength (try a softer reed or `-D tip_opening_mm=1.3`); if
it will not speak at all, the table leaks (sand it).

## Log

- 2026-10-30: reed trials postponed. Blown without a reed the mouthpiece
  speaks on its own (the window edge works as a notch, quena-like), so the
  reed videos are dropped from the first recording round.
