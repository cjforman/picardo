# The lyrebird, and what a printed instrument can borrow from it

Research note for the picardo simulator (brief v2, step 1). 2026-10-31.

## What the bird does

The superb lyrebird (*Menura novaehollandiae*) and Albert's lyrebird
(*M. alberti*) are basal oscines: the Menuridae, with the scrub-birds
(*Atrichornis*), are the sister group of all other songbirds. A male's
display song is mostly mimicry of other forest birds, accurate enough to
fool the birds being mimicked (Dalziell and Magrath 2012, *Anim. Behav.*,
"Fooling the experts"). Dalziell et al. (2021, *Curr. Biol.*) showed that
males also produce the illusion of a mixed-species mobbing flock: passages
in which two species' calls, or two individuals of one species, appear to
overlap, and which playback shows birds accept as real. The famous
mechanical sounds (camera shutters, chainsaws) come from a few captive or
park birds; they are real but anecdotal, not a measured repertoire.

The range has three ingredients, each well established in songbirds
generally; none of them has been measured physiologically in a lyrebird
(no airflow or muscle recordings exist for *Menura* that I could find; the
two-voice reading of the flock illusion is an inference from other
songbirds, and Dalziell herself only says a specialised syrinx is
"suspected").

1. **Two independent sources.** The songbird syrinx sits where the trachea
   splits into the two bronchi, and each bronchus has its own sound source:
   a pair of labia (medial and lateral) that close the airway and are set
   into flow-induced vibration. Goller and Larsen (1997, *PNAS*) filmed this
   and showed it is the labia, not the medial tympaniform membranes, that
   oscillate. Each side has its own airflow, gated by its own muscles, and
   its own pitch control. Suthers (1990, *Nature*) measured flow in each
   bronchus of singing thrashers and catbirds and found the two sides
   producing different notes at the same time ("two-voice" song), or
   handing a sweep from one side to the other mid-note (cardinals, with the
   left side taking the low part and the right the high part).
2. **Fast control of tension and flow.** Pitch rises with labial tension
   (the ventral syringeal muscle pulls the labia longer; Düring et al.
   2017, *Sci. Rep.*, measured a 350 to 800 Hz range from that muscle alone
   in the zebra finch) and with driving pressure (Amador and Margoliash
   2013, *J. Neurosci.*). The syringeal muscles are among the fastest
   vertebrate muscles known ("superfast", Elemans et al. 2008, *PLoS ONE*;
   twitch times of a few milliseconds, able to modulate at 100 to 250 Hz),
   so a parameter can be changed within one cycle of a low note. A
   two-parameter normal-form oscillator driven by pressure and tension
   gestures reproduces canary song (Gardner, Cecchi and Magnasco 2001,
   *PRL*; Mindlin and Laje, *The Physics of Birdsong*, 2005). The source is
   the same myoelastic-aerodynamic kind as the human larynx (Elemans et al.
   2015, *Nat. Commun.*).
3. **A tunable filter.** The trachea, the oropharyngeal-oesophageal cavity
   and the beak form the upper vocal tract. Nowicki (1987, *Nature*) put
   singing birds in heliox and found that their pure-tone song grew
   overtones: the tract normally suppresses them, so it must track the
   fundamental. Riede, Suthers, Fletcher and Blevins (2006, *PNAS*) showed
   the mechanism in cardinals: the oropharyngeal-oesophageal cavity expands
   and contracts as a Helmholtz resonator tuned to the note being sung, with
   the beak gape as its neck (beak gape rising with frequency: Westneat et
   al. 1993, Hoese et al. 2000, *J. Exp. Biol.*). The filter is a moving
   formant, not a fixed one.

## The "simplest syrinx" claim, checked

The brief says the lyrebird has one of the simplest songbird syrinxes,
"three pairs of intrinsic muscles against seven in most oscines". Half
right:

- **Three pairs is right**, and it is old: Forbes (1882) described *Menura*
  as having "but three pairs of muscles, peculiarly arranged", against the
  "normal complement of four pairs" of an oscine syrinx; Ames (1971, *Bull.
  Peabody Mus. Nat. Hist.* 37) treats the relatively simple syrinx of
  *Menura* and *Atrichornis* as the primitive condition within the
  oscines; Gaunt (1983, *Auk* 100) lists *Menura* with three pairs.
- **"Seven in most oscines" overstates the comparison.** The classical count
  is four pairs; modern counts run from four to nine depending on how the
  muscle slips are divided (Gaunt 1983), and the zebra finch, the best
  dissected species, now has seven or more named intrinsic muscles (Düring
  et al. 2013, *BMC Biol.*; two more found by synchrotron CT, Adam et al.
  2025, *Phil. Trans. B*). Parrots have two. Some popular sources call the
  lyrebird syrinx "the most complexly muscled of the passerines"; that is
  not supported by the anatomical literature I found.
- **The conclusion stands.** Gaunt (1983) notes that vocal versatility is
  not tied to the number of intrinsic muscles, and the lyrebird, with
  fewer than a typical oscine, is the most versatile mimic known. Its range
  comes from control (two sides, fast tension and flow, a moving filter)
  rather than from extra hardware. That is the useful lesson for a printed
  instrument: a few well-chosen degrees of freedom driven fast beat many
  fixed ones.

## The one difference that matters for us

A songbird's labium is a **self-pitched** source: its frequency is set by
its own tension and mass, and the tract filters it without taking control
of it (the tract resonances sit near or above the note, and the bird moves
them to follow). A flue jet is the opposite: a **slaved** source with no
pitch of its own, locked to whichever bore resonance it drives. Two jets on
one bore lock to the same mode; a jet cannot sing a note the bore does not
have. So "two sources into one filter", the lyrebird's trick, needs a
self-pitched source in the instrument, or two resonators:

- A **free reed** (a tongue swinging through a slot, as in a harmonica or a
  sheng) is self-pitched: it sounds at its own cantilever frequency, nearly
  regardless of the pipe. A printed PLA tongue is in the audio range at
  printable sizes: for a cantilever of thickness t and free length L,
  f1 = 0.162 (t / L^2) sqrt(E / rho), about 270 t/L^2 in SI for PLA
  (E 3.5 GPa, rho 1240 kg/m^3): 0.6 mm by 20 mm gives about 400 Hz,
  0.6 by 14 gives 830 Hz. PLA damps far more than brass (loss factor about
  0.01 to 0.03 against 1e-4) and fatigues, so it will be breathier and may
  not last long; that is the experiment.
- A **membrane valve** (two TPU lips, labium-like) is pitched partly by its
  own tension and partly by what it drives. With a short or weak resonator
  it is self-pitched (the human larynx); on a strong bore it locks (brass
  lips).
- **Two bores** (a double flute) give two slaved voices that are truly
  independent, at the cost of a second set of finger holes.

## What a printed instrument can borrow

1. **Two sources, one filter.** A jet on the bore (slaved, the melody) plus
   a free reed or membrane source of its own pitch (a drone, or a second
   voice set by a slide), both feeding the same bore and bell. Each source
   has its own air path from the mouth, with a thumb valve on the second,
   as the bird gates each bronchus. Where both are slaved to the same bore,
   expect mode locking, not two voices (see the coupler entries in
   `mechanism_catalogue.md`).
2. **Membrane sources, not only jets.** Labium-like TPU lips are the
   printable analogue of the syrinx. Their pitch moves with breath pressure
   and with tension, which a finger can set (a lever stretching the
   membrane, or a finger pressing its edge, shortening the vibrating part).
3. **A moving formant.** The bird's tract follows the note. A finger-sized
   Helmholtz chamber with a variable neck (a thumb half-covering a port, a
   sliding sleeve over a slot), or a variable bell aperture at the foot
   (the beak), gives a formant the player moves while playing, the "wah"
   of the instrument. A fixed stub gives a fixed formant (measured here:
   the Stub section).
4. **Levers fast enough to matter.** In the bird every lever moves within a
   cycle or two. On a printed instrument the realistic real-time levers,
   in order of speed, are:
   - breath pressure (the jet's register and brightness, a membrane's
     pitch and level; tens of milliseconds);
   - tonguing and a second air path gated by the tongue or a thumb valve
     (the second source on or off; tens of milliseconds);
   - fingers over side ports: finger holes, half-holing, a thumb over a
     feedback port or a Helmholtz neck (tens of milliseconds);
   - slides and levers (a stub length, membrane tension, an aperture; a
     tenth of a second or so).
   Vibrato from breath or a finger shaking over a port is the nearest thing
   to the bird's superfast modulation; anything faster than about 10 Hz has
   to be built into the acoustics (beating between two sources, a coupler).

## What not to copy

The bird's sources are millimetre-scale soft tissue under tens of
kilopascals of air-sac pressure (songbird subsyringeal pressures are
typically 1 to 4 kPa, several times a recorder's), with active muscular
damping. A printed membrane at mouth pressures of 0.3 to 3 kPa will be
lower in frequency, softer, and noisier for its size; the wide FM sweeps of
bird whistles (an octave in 50 ms) are control, not geometry, and in our
instrument would need a slide or a pressure gesture, which is a player's
job. Step 5 of the brief will separate geometry from control for each
target on that basis.

## References

- Adam, I. et al. (2025). A synchrotron X-ray CT-based 3D atlas of the
  songbird syrinx... *Phil. Trans. R. Soc. B*. doi:10.1098/rstb.2023.0430
- Amador, A., Margoliash, D. (2013). A mechanism for frequency modulation in
  songbirds shared with humans. *J. Neurosci.* 33:11136.
- Ames, P. L. (1971). The morphology of the syrinx in passerine birds.
  *Bull. Peabody Mus. Nat. Hist.* 37.
- Dalziell, A. H., Magrath, R. D. (2012). Fooling the experts: accurate vocal
  mimicry in the song of the superb lyrebird. *Anim. Behav.* 83:1401.
- Dalziell, A. H. et al. (2021). Male lyrebirds create a complex acoustic
  illusion of a mobbing flock during courtship and copulation. *Curr.
  Biol.* 31:1970.
- Düring, D. N. et al. (2013). The songbird syrinx morphome. *BMC Biol.*
  11:1.
- Düring, D. N., Knörlein, B. J., Elemans, C. P. H. (2017). In situ vocal
  fold properties and pitch prediction... *Sci. Rep.* 7:11296.
- Elemans, C. P. H. et al. (2008). Superfast muscles control dove's trill.
  (and the songbird syringeal muscle papers of that group); Elemans et al.
  (2015). Universal mechanisms of sound production and control in birds
  and mammals. *Nat. Commun.* 6:8978.
- Forbes, W. A. (1882). On the convoluted trachea... and the syrinx of
  *Atrichia* (quoted via the *Atrichornis* literature).
- Gardner, T., Cecchi, G., Magnasco, M. (2001). Simple motor gestures for
  birdsongs. *Phys. Rev. Lett.* 87:208101.
- Gaunt, A. S. (1983). An hypothesis concerning the relationship of
  syringeal structure to vocal abilities. *Auk* 100:853.
- Goller, F., Larsen, O. N. (1997). A new mechanism of sound generation in
  songbirds. *PNAS* 94:14787.
- Mindlin, G. B., Laje, R. (2005). *The Physics of Birdsong*. Springer.
- Nowicki, S. (1987). Vocal tract resonances in oscine bird sound
  production: evidence from birdsongs in a helium atmosphere. *Nature*
  325:53.
- Riede, T., Suthers, R. A., Fletcher, N. H., Blevins, W. E. (2006).
  Songbirds tune their vocal tract to the fundamental frequency of their
  song. *PNAS* 103:5543.
- Suthers, R. A. (1990). Contributions to birdsong from the left and right
  sides of the intact syrinx. *Nature* 347:473.
- Westneat, M. W. et al. (1993). Kinematics of birdsong: functional
  correlation of cranial movements and acoustic features in sparrows.
  *J. Exp. Biol.* 182:147. Hoese, W. J. et al. (2000). Vocal tract function
  in birdsong production: experimental manipulation of beak movements.
  *J. Exp. Biol.* 203:1845.

Checked this session against sources found by search: the three-pair count
(Forbes, Ames, Gaunt), Gaunt's 4 to 9 range and parrots' two, the 2021
mobbing-flock illusion and Dalziell's "suspected" specialised syrinx,
Düring 2013 and 2017, Adam 2025, Amador 2013. The rest are standard
references cited from memory; page numbers should be checked before any of
this is quoted outside the project.
