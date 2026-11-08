# Picardo simulator gallery

Rendered by `python -m synth.gallery` (synth/gallery.py). Each WAV is normalised; the level column is the true level at the microphone (dB SPL at 0.4 m). Grades: M measured here, S standard physics, X speculative. Only the jet on the v3 bore has been compared with recordings.

| file | what | grade | dB SPL |
|---|---|---|---|
| [sections.wav](sections.wav) | Jet on the v3 bore: Straight, Stub, Bulge (D5) | M | 82.2 |
| [scale.wav](scale.wav) | Jet scale on the v3 Straight | M | 79.9 |
| [crescendo.wav](crescendo.wav) | Crescendo on D5, 150 to 2500 Pa (Straight) | M/S | 86.3 |
| [twinjet.wav](twinjet.wav) | Two flues on one window (cut-ups 5.5 and 3 mm), crescendo | X | 83.2 |
| [ocarina.wav](ocarina.wav) | Jet on a Helmholtz cavity: a 20 cm3 ocarina, holes 0 1 2 3 4 2 0 | S | 95.0 |
| [reed.wav](reed.wav) | Single reed on the reed head + v3 body (clarinet mode), the seven D fingerings | S | 69.9 |
| [multiphonic.wav](multiphonic.wav) | Reed with cross fingerings (holes 3+6, then 2+4+6 open) | S | 79.7 |
| [lips.wav](lips.wav) | The player's lips on the small cup of test print 1: a call on modes 1 to 4 | S | 96.5 |
| [freereed.wav](freereed.wav) | Free reed in free air: PLA tongue, then brass tongue | X / S | 90.8 |
| [lyrebird.wav](lyrebird.wav) | Two voices: jet melody with a brass A4 free reed beside it (two filters), then the same reed set into the bore wall (one filter) | X | 84.0 |
| [aeolian.wav](aeolian.wav) | Aeolian strand chord (0.8, 1.2, 1.8 mm) in a breath swell; alone (normalised), then at true level beside the jet's D5 | S tone, X lock-in | 80.1 |
| [noise.wav](noise.wav) | Noise port (1 mm slit at 30 m/s): alone (normalised), then at its estimated level with the jet | S | 79.7 |
| [dizi.wav](dizi.wav) | Dizi film: the Straight plain, then with a film over a 6 mm hole 60 mm from the labium | S kind, X model | 82.1 |
| [feedback.wav](feedback.wav) | Feedback tube (120 mm, 4 mm) from the bore to the windway: side branch only, then with 30 % of its pressure modulating the jet, then with a lossy entrance (1.65 both ways), then a Tesla-like one (0.3 in, 3.0 out: the same mean loss, rectifying) | S model, X strength | 86.2 |

**sections.wav**: The validated source on the three measured sections, in that order. The Stub's missing third harmonic is the model's surest prediction; its even harmonics on Stub and Bulge are not trusted (they failed against the recordings).

**scale.wav**: D5 to C#6, the six finger holes opened from the foot. Pitch from the calibrated 1D model (13 cents rms on the real scale).

**crescendo.wav**: Blowing harder brightens the note and flips the register. The model's first register spans a wider pressure range than the real head's.

**twinjet.wav**: Catalogue C2. The short-cut-up jet prefers higher modes than the long one; at some pressures both regimes can be sustained at once. Mostly the stronger one wins.

**ocarina.wav**: Catalogue A6. Pitch set by the total open area over the volume, not by where the holes are. Nearly sinusoidal: no harmonic resonances above.

**reed.wav**: Catalogue A2. D to G speak an octave and more below the whistle (257 to 329 Hz) with odd harmonics only, the clarinet signature. A to C# squeal near the reed's own resonance: with the flute's large holes open the bore's peaks are too weak to hold a reed. A reed body needs smaller holes in its own places (sim/reed.py).

**multiphonic.wav**: Catalogue C5. Cross fingerings put the bore's resonances off the harmonic series, the recipe for a woodwind multiphonic. Here the reed locks instead: both fingerings give a plain harmonic series (364 and 401 Hz) with strong upper partials, an edgy, nasal tone rather than a beating chord. Locking is the commoner outcome (catalogue C1); a multiphonic needs a fingering found by search.

**lips.wav**: Catalogue A3, the most certain new source: on the small cup of test print 1 the body becomes a cylindrical cornett, and the lip tension picks the mode (1st to 4th here, D fingering). The first sits below its broad peak and bends with the lips; the upper ones slot.

**freereed.wav**: Catalogue A7, self-pitched: each sounds at its own tongue frequency (830, 890 Hz) whatever the breath. The PLA tongue needs about 1.5 kPa to start (its damping is a hundred times brass's); the flutter force that drives both is a phenomenological term.

**lyrebird.wav**: The lyrebird's lesson tried both ways. Beside the bore, radiating on its own, the self-pitched reed is a true second voice under the fingered melody. Set into the bore wall it fails twice over: its open slot is a leak that damps the bore's first mode, and when it sounds it captures the window flow, so the jet, which has no pitch of its own, follows it. Two voices in one tube need a second source that is closed when silent (a beating reed, lips), or its own filter.

**aeolian.wav**: Catalogue A4. Each strand whistles at 0.2 U / D and slides with the breath; tuned to the shedding, they still do not lock (PLA is too heavy and damped in air). At its physical level the chord is barely audible against the whistle: about 20 dB down.

**noise.wav**: Catalogue A8: a breath-noise colour for breathy targets.

**dizi.wav**: Catalogue B8. The film is soft until it goes taut, then hard, so it buzzes: a few dB more upper partials here. A slacker, heavier film (a resonance near 400 Hz) acted as a mass-loaded hole and threw the jet off D5 altogether. The film's stiffness law and slack are guesses; a film over a printed ring is a one-evening test.

**feedback.wav**: Catalogue D1 and D3. The tube acts first as a closed side branch: it moves the first mode from 590 to 552 Hz, and in every variant the jet then holds two regimes at once, a multiphonic: 552 Hz under a dominant oscillation at 3064 Hz, with sum and difference tones 552 Hz apart (2512, 3616, 5576, 6128 Hz). Feeding 30 % of the tube's pressure to the jet strengthens the 552 Hz voice by about 11 dB. The third and fourth clips separate a Tesla valve's two effects: the rectifying entrance sounds the same as the symmetric one of equal mean loss (within 0.2 dB), so the rectification adds nothing at these amplitudes. Test print 1 maps the branch by length: this is the zone where its quarter-wave crosses D5, and the fitted model also holds two regimes on the plain bore at 700 Pa, so the multiphonic is the jet model's guess.
