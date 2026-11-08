# Picardo simulator, steps 1 and 2: hand-over (2026-10-31)

Session working in `D:\Source\DigitalSynth` on `notes/picardo_simulator_brief_v2.md`.
Stopped for the owner's review after step 2, as the brief says. Nothing
committed, nothing printed, nothing downloaded, nothing rented.

## Update 2026-11-01 (evening): test print 1 designed and predicted

Two cup mouthpieces and section D (side port with a socket for a pinched 4 mm
silicone tube, plus a plug) on one plate, v3 joint. Spec design/testprint.json,
predictions synth/out/testprint/predictions.md (python -m synth.testprint all).
Lip model corrected (swept-flow sign pumped energy; lips now a sideways valve).
Section D: D5 flat to -50 c below 110 mm, wolf/multiphonic zone 130-160 mm,
sharp 30-70 c at 180-240 mm. Cups: bendable first register, slotted modes 2-3.
Parts need a session in D:/Source/Edwin with /part; no print without owner yes.

## Files

- `notes/lyrebird.md`: the lyrebird research. Three pairs of intrinsic
  syringeal muscles is confirmed (Forbes 1882, Ames 1971, Gaunt 1983), but
  "seven in most oscines" is not: the classical count is four, modern counts
  four to nine. The key lesson for the instrument: a songbird labium is a
  self-pitched source, a flue jet is slaved to the bore, so two voices need
  a self-pitched printed source (free reed, membrane, the player's lips) or
  a second bore.
- `notes/mechanism_catalogue.md`: the catalogue with M/S/X grades and the
  push-backs (Tesla valve useless at acoustic amplitudes and a noise source
  in the windway; printed strands will not lock in, Scruton number 10 to
  30; strands as sympathetic resonators do nothing; no acoustic ring
  modulator, only intermodulation and locking).
- `synth/`: the modular time-domain framework (per-sample Thevenin
  one-ports, reflection-function bores from the 1D model, jet-drive source,
  radiation), CLI `python -m synth render`, validation `python -m synth.validate`,
  9 unit tests (`synth/test_synth.py`), measured-data helper `synth/measure.py`,
  geometries of the recorded instruments in `synth/instruments/`.
- `notes/synth.md`: equations, decisions, validation results.
- `sim/voice.py`: refactored only to expose the chain matrix (`bore_chain`);
  existing tests pass.

## Update 2026-11-01 (later): catalogue modules and a listening gallery

Junction loss at the section ruled out. On the owner's request the whole
catalogue became modules (synth/sources.py, branches.py, junction.py) with
a gallery of 14 WAVs (python -m synth.gallery; synth/out/gallery/) and a
private listening page https://claude.ai/artifact/QWnwSo3ZaQ21X4WexLvm7u .
25 tests pass. Main findings: lips on a cup mouthpiece = surest new voice;
PLA free reed marginal (brass fine); a free reed in the bore wall damps the
bore and captures the jet (two voices need a closing valve or own filter);
strands/slits ~20 dB down; Tesla rectification inaudible (0.2 dB); a
feedback tube makes a jet multiphonic (speculative, print to test). See
notes/synth.md "The catalogue as modules".

## Update 2026-11-01: v3 recorded and analysed

v3 recordings in `3DParts/recorder_set/V3_*.MOV` (WAVs beside them). v3 is
in tune as built (mouth correction 25.5 mm). The v2-fitted prediction
failed; refitted on v3 Straight (2.9 dB) the model still mispredicts Stub
and Bulge by 7 to 23 dB at H2-H4 (constant and low-pass jet gain). A direct
test rejected the harmonic-feedback hypothesis. Robust disagreement:
inserting either section lowers the model's even harmonics; the recordings
raise them. Next: measure blowing pressure (water manometer), then a
nonlinear junction loss. Owner's design principle: one material + player
skill first, other simple materials allowed, no electronics (also in
memory and the catalogue). Details in notes/synth.md "Validation on v3".

## Validation result: decision 4 NOT met on v2

- Data: head v2 recordings of 2026-10-30 (the brief's v3 numbers are the
  newer head; v3 is not recorded yet). Measured value = median over all
  ~650 first-register D5 frames per section, because breath alone moves H3
  of the Straight from -14 to -34 dB. The Straight's H4/H5 and the Stub's
  H3-H5 sit within 1-8 dB of the breath-noise floor.
- Ensemble fit on the Straight (grid over labium offset, amplification,
  alpha_v or c_p/U, noise, pressure, recording-chain tilt): 2.1 dB rms.
  Predicted Stub H2..H5 -13, -16, -8, -4 dB; Bulge -12, -13, -13, -7 dB
  (model minus measured). The model makes Stub and Bulge darker; the
  recordings have them brighter (Bulge H3 +13 dB). Robust across all three
  grid runs (`synth/out/run1..3`).
- Register: the model overblows all three to the octave at ~1.6 kPa and
  holds the first register over ~10x in pressure; measured Straight/Bulge
  go to the twelfth, the Stub to the octave.
- Diagnosis: the model's harmonic levels are dominated by the jet's own
  feedback at 2f and 3f (same gain, pure delay); a real jet thickens and
  loses response at the harmonics. Next model change: a frequency-falling
  jet receptivity/amplification, fitted on the Straight.
- Owner (mid-session): v3 is much better controlled; validate on v3. Done:
  `python -m synth.validate --head v3 --recordings straight=..,stub=..,bulge=..`
  is ready, and a v3 prediction made before the recording is in
  `synth/out/prediction_D5_v3.*`. Suggest the v3 videos end with a second
  Straight take, to test whether the common +5 dB H2 on Stub and Bulge is a
  block shift between videos.
