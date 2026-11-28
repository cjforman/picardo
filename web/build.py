"""web/build.py: the Picardo website (the DigitalSynth project's pages), a
static site written to docs/ and published as cjforman.github.io/picardo
from a site-only repository (see web/publish.md).

    python -m web.build          tmviz env; MP3s made with ffmpeg from the SymbolicTM env

Pages:
    index.html          the concept, progress so far, what is still to do
    results.html        the printed instrument: tuning, voices, what printing taught
    simulators.html     the bore model, the time-domain synthesizer, the tune player
    sound-lab.html      the catalogue gallery (synth/out/gallery), each clip graded
    validation.html     the v3 recordings against the jet model (decision 4)
    test-print-1.html   cups and section D: predictions made before printing

Everything is generated from files the simulator and the analysis already
write; rerun after synth.gallery, synth.testprint or synth.validate.  Audio
is re-encoded to mono MP3 (96 kbit/s) so the repository stays small; the
images are copied from synth/out and the parts folder (renders and plots
only, never STL or G-code).
"""
import html
import json
import math
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from synth import gallery_page  # noqa: E402

DOCS = os.path.join(ROOT, "docs")
OUT = os.path.join(ROOT, "synth", "out")
PARTS = r"D:\OneDrive\work\Org\Forman\3DParts\picardo"
FFMPEG = os.environ.get("FFMPEG", r"C:\Users\User\.conda\envs\SymbolicTM\Library\bin\ffmpeg.exe")

IMAGES = {
    "recorder_set.png": os.path.join(PARTS, "recorder_set", "recorder_set.blender.png"),
    "testprint_1_cut.png": os.path.join(PARTS, "testprint_1", "testprint_1_cut.png"),
    "validation_D5_v3.png": os.path.join(OUT, "validation_D5_v3.png"),
    "assembly_exploded.png": os.path.join(PARTS, "recorder_set", "assembly_exploded.png"),
}

NAV = [("index.html", "Home"), ("results.html", "Results"), ("simulators.html", "Simulators"),
       ("sound-lab.html", "Sound Lab"), ("validation.html", "Validation"), ("test-print-1.html", "Test print 1")]

EXTRA_CSS = """
.site-nav{display:flex; flex-wrap:wrap; gap:6px 18px; align-items:baseline; border-bottom:1px solid var(--rule);
  padding-bottom:12px}
.site-nav .brand{font-family:var(--display); font-weight:700; font-size:1.05rem; color:var(--ink);
  text-decoration:none; margin-right:auto}
.site-nav a{color:var(--muted); text-decoration:none; font-family:var(--display); font-size:.95rem}
.site-nav a[aria-current="page"]{color:var(--accent); text-decoration:underline; text-underline-offset:4px}
.site-nav a:hover{color:var(--ink)}
a{color:var(--accent)}
figure{margin:0; display:flex; flex-direction:column; gap:8px}
figure img{width:100%; height:auto; border-radius:6px; border:1px solid var(--rule); background:#fff}
figcaption{font-size:.88rem; color:var(--muted)}
.prose{display:flex; flex-direction:column; gap:12px; max-width:70ch}
.prose p, .prose ul{margin:0}
.prose li{margin-bottom:4px}
.table-wrap{overflow-x:auto; border:1px solid var(--rule); border-radius:6px; background:var(--panel)}
table{border-collapse:collapse; width:100%; font-size:.9rem}
th,td{padding:7px 10px; text-align:left; border-bottom:1px solid var(--rule); white-space:nowrap}
th{font-family:var(--display); font-weight:600; background:var(--track)}
td.num, th.num{text-align:right; font-variant-numeric:tabular-nums; font-family:var(--mono); font-size:.84rem}
tr:last-child td{border-bottom:none}
.status{display:inline-block; font-family:var(--mono); font-size:.75rem; padding:2px 8px; border-radius:4px;
  background:var(--track); color:var(--ink)}
.timeline{list-style:none; padding:0; margin:0; display:flex; flex-direction:column; gap:10px}
.timeline li{display:grid; grid-template-columns:7.5em 1fr; gap:12px}
.timeline .when{font-family:var(--mono); font-size:.8rem; color:var(--muted); padding-top:3px}
.cards{display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:14px}
.card{background:var(--panel); border:1px solid var(--rule); border-radius:6px; padding:14px 16px;
  display:flex; flex-direction:column; gap:6px; text-decoration:none; color:var(--ink)}
.card:hover{border-color:var(--accent)}
.card b{font-family:var(--display)}
.card span{color:var(--muted); font-size:.92rem}
.intro p.lead{color:var(--ink); font-size:1.12rem}
.todo{list-style:none; padding:0; margin:0; display:flex; flex-direction:column; gap:8px; max-width:70ch}
.todo li{display:grid; grid-template-columns:1.4em 1fr; gap:8px}
.todo li::before{content:""; width:.85em; height:.85em; border:2px solid var(--accent); border-radius:3px; margin-top:.35em}
.todo b{font-family:var(--display)}
.split{display:grid; grid-template-columns:minmax(0,1fr) minmax(0,260px); gap:24px; align-items:start}
.split figure img{max-height:520px; object-fit:contain}
pre{margin:0; padding:12px 14px; background:var(--panel); border:1px solid var(--rule); border-radius:6px;
  font-family:var(--mono); font-size:.8rem; overflow-x:auto}
@media (max-width:640px){.split{grid-template-columns:1fr}}
@media (max-width:520px){.timeline li{grid-template-columns:1fr; gap:2px}}
"""


def page(name, title, body, description):
    cur = ' aria-current="page"'
    nav = "".join(f'<a href="{href}"{cur if href == name else ""}>{label}</a>' for href, label in NAV)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(description)}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Familjen+Grotesk:wght@500;700&family=JetBrains+Mono:wght@400;700&family=Source+Serif+4:opsz,wght@8..60,400;8..60,600&display=swap">
<style>{gallery_page.CSS}{EXTRA_CSS}</style>
</head>
<body>
<div class="wrap">
<nav class="site-nav" aria-label="Site"><a class="brand" href="index.html">Picardo</a>{nav}</nav>
{body}
<footer><p>Picardo: a 3D-printed wind instrument designed with a physical-model simulator, by Chris Forman
with Claude. The pages are generated from the project's own outputs (project name in the code: DigitalSynth).</p></footer>
</div>
</body>
</html>
"""


def write(name, text):
    with open(os.path.join(DOCS, name), "w", encoding="utf-8") as fh:
        fh.write(text)


def mp3(src, dst_name):
    """Mono 96 kbit/s MP3 of a WAV into docs/audio, if missing or older than the WAV."""
    dst = os.path.join(DOCS, "audio", dst_name)
    if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src):
        subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", src, "-ac", "1", "-b:a", "96k", dst], check=True)
    return "audio/" + dst_name


def audio(src, label=None):
    cap = f'<span class="meta">{html.escape(label)}</span>' if label else ""
    return f'<div class="player"><audio controls preload="none" src="{src}"></audio>{cap}</div>'


# ---- pages ------------------------------------------------------------------------------

def home():
    body = """
<header class="intro">
  <span class="eyebrow">A wind instrument whose voices are chosen by fingers</span>
  <h1>Picardo</h1>
  <p class="lead">The Picardo is my attempt at a broader class of musical instrument called a Digital Synthesizer,
  in which we use human digits to emulate sounds rather than electronics. This is AI setting a challenge for
  humans: to play the Picardo to its full extent.</p>
  <p>It is a 3D-printed fipple flute that is meant to do what a synthesizer does, with air. A jet of breath drives a
  printed bore, the finger holes pick the pitch, and swappable voice sections between the head and the body
  change the timbre. No electronics: lungs, fingers and a clever shape in plastic.</p>
  <p>The name is for the flute Captain Picard learns in <i>The Inner Light</i>, which was a D whistle like this
  one. The aim is one instrument with many voices, set by plug-in acoustic parts, and designed backwards: choose
  a sound, then compute the airway that makes it.</p>
</header>
<div class="split">
<section class="group"><h2>How the project works</h2>
<div class="prose">
<p>It runs as a loop. A physical model proposes geometry. A tool-changing 3D printer makes it in PLA. A phone
records it. The recordings then judge the model, and the model is corrected before it proposes anything else.</p>
<p>Every prediction is written down before the part is printed, so a recording is a test and not another fit.
Where the model fails, the page says so. The <a href="validation.html">validation</a> page is mostly about a
disagreement that is still unexplained.</p>
<p>The project is built by one person working with an AI model, Claude, which writes the models, designs
the parts and drives the printer. The playing is left to the human.</p>
</div></section>
<figure><img src="img/assembly_exploded.png" alt="Exploded view of the instrument: a head with its block, three interchangeable voice sections, a reed mouthpiece, and the six-hole body" width="1000" height="1200">
<figcaption>The parts: head and block, the three voice sections (Straight, Stub, Bulge), a reed mouthpiece for the same socket, and the six-hole body.</figcaption></figure>
</div>
<section class="group"><h2>Progress so far</h2>
<ol class="timeline">
  <li><span class="when">29 Oct 2026</span><span>A baseline six-hole whistle in D, designed with a 1D model of the bore and printed in two pieces. The first head hissed; a second, with a separate block, played.</span></li>
  <li><span class="when">30 Oct</span><span>Three voice sections printed and recorded. The Stub, a closed side branch, removes the third harmonic as designed; the Bulge brightens the tone. The model was calibrated on the measured scale.</span></li>
  <li><span class="when">31 Oct</span><span>Version 3: holes repositioned from the calibrated model and a head with a longer window. It plays within about 20 cents as printed, and the low register no longer needs the softest breath.</span></li>
  <li><span class="when">1 Nov</span><span>A time-domain synthesizer of the instrument. It fits the plain section within 3 dB and predicts the Stub's notch, but gets the even harmonics of the other sections wrong: the open problem.</span></li>
  <li><span class="when">1 Nov</span><span>A catalogue of other printable sound mechanisms (lips, reeds, free reeds, strands, films, feedback tubes) built as simulator modules and rendered as sound.</span></li>
  <li><span class="when">2 Nov</span><span>Test print 1: two cup mouthpieces for the lips and a section with a side tube the player pinches. Printed; the fits need rework before recording.</span></li>
  <li><span class="when">8 Nov</span><span>A tune player: the simulator plays whole melodies on the model of the printed instrument, note by note, and reports which notes will not speak.</span></li>
</ol></section>
<section class="group"><h2>Still to do</h2>
<ul class="todo">
  <li><span><b>Measure the blowing pressure.</b> A water manometer at the windway turns the model's biggest unknown into data.</span></li>
  <li><span><b>Finish test print 1.</b> Rework the fits, record the cups and the pinched side tube, and score the predictions.</span></li>
  <li><span><b>Explain the even harmonics.</b> Find why the model darkens the Stub and Bulge where the recordings brighten them.</span></li>
  <li><span><b>Check the tune player on the instrument.</b> It says the top two notes will not speak and the Stub plays three notes flat.</span></li>
  <li><span><b>Design the jumper body.</b> One body with side ports between the finger holes, and small plug-in parts that set the voice.</span></li>
  <li><span><b>Map the reachable sounds.</b> Sweep every lever in the simulator, then search for geometries that match target voices.</span></li>
  <li><span><b>Add a second source.</b> Lips on a cup, or a noise port beside the jet, feeding the same pipe.</span></li>
</ul></section>
<section class="group"><h2>The design principle</h2>
<div class="prose"><p>One material and the player's skill first: a clever shape in PLA that a musician has to learn to play.
Other simple materials (a silicone tube, a metal reed) are allowed where the physics needs them. No electronics.</p></div></section>
<section class="group"><h2>Pages</h2><div class="cards">
  <a class="card" href="results.html"><b>Results</b><span>The printed instrument: how well it is in tune, what the voice sections do, and what printing taught.</span></a>
  <a class="card" href="simulators.html"><b>Simulators</b><span>The bore model, the time-domain synthesizer and the tune player, with sounds to hear.</span></a>
  <a class="card" href="sound-lab.html"><b>Sound Lab</b><span>Every mechanism in the catalogue, computed and graded by how far its physics can be trusted.</span></a>
  <a class="card" href="validation.html"><b>Validation</b><span>The v3 recordings against the model: what it gets right, and the disagreement still unexplained.</span></a>
  <a class="card" href="test-print-1.html"><b>Test print 1</b><span>Cups for the lips and a pinched side tube, with the predictions written before printing.</span></a>
</div></section>
"""
    write("index.html", page("index.html", "Picardo", body,
                             "Picardo: a 3D-printed wind instrument whose voices are chosen by the fingers, designed "
                             "with a physical-model simulator."))


ET = {"D5": 587.33, "E5": 659.26, "F#5": 739.99, "G5": 783.99, "A5": 880.0, "B5": 987.77, "C#6": 1108.73}
FINGER = {"D5": "XXX XXX", "E5": "XXX XXO", "F#5": "XXX XOO", "G5": "XXX OOO", "A5": "XXO OOO", "B5": "XOO OOO",
          "C#6": "OOO OOO"}


def results():
    with open(os.path.join(ROOT, "design", "calibration_v3.json")) as fh:
        cal = json.load(fh)
    rows = []
    for n, target in ET.items():
        takes = cal["measured_hz"][n]
        mean = sum(takes) / len(takes)
        cents = [1200 * math.log2(f / target) for f in takes]
        rows.append(f'<tr><td>{html.escape(n)}</td><td><code>{FINGER[n]}</code></td><td class="num">{target:.0f}</td>'
                    f'<td class="num">{mean:.0f}</td><td class="num">{1200 * math.log2(mean / target):+.0f}</td>'
                    f'<td class="num">{min(cents):+.0f} to {max(cents):+.0f}</td></tr>')
    sec_rows = "".join(f'<tr><td>{html.escape(n)}</td>' + "".join(f'<td class="num">{v:+.1f}</td>' for v in h[:4])
                       + "</tr>" for n, k, h in V3_TABLE)
    body = f"""
<header class="intro">
  <span class="eyebrow">What the printed instrument does</span>
  <h1>Results</h1>
  <p>Everything on this page was measured on printed parts with a phone's microphone, then analysed frame by
  frame for pitch and harmonic levels. The instrument is a six-hole whistle in D: 13.5 mm bore, 259 mm from the
  labium to the foot, printed standing in PLA with a 0.4 mm nozzle.</p>
</header>
<section class="group"><h2>In tune as printed, to about 20 cents</h2>
<div class="prose"><p>The first body played flat, by 20 cents at the bottom of the scale and about a semitone at the top. Its recorded scale calibrated the model: the
mouth of the pipe acts 27 mm longer than drawn, and printed holes act 1.1 mm smaller than drawn. Version 3 was
designed from the calibrated model and printed once. Three takes of its scale, against equal temperament at
A 440 (X closed, O open, top hand first):</p></div>
<div class="table-wrap"><table>
<thead><tr><th>note</th><th>fingering</th><th class="num">target Hz</th><th class="num">played Hz</th>
<th class="num">cents</th><th class="num">range over takes</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div>
<div class="prose"><p>The lower four notes run 16 to 30 cents sharp and the upper three are on pitch. Against the
model's own prediction the scale is 17 cents rms as printed, and {cal["mouth_only_rms_cents"]:.0f} after refitting
one number, the mouth correction. The spread between takes, from breath alone, is 20 to 30 cents, so the next
gain in tuning has to come from the player.</p></div></section>
<section class="group"><h2>The window decides how it plays</h2>
<div class="prose"><p>The second head held its low register only at the softest breath. The pressure at which a
flue pipe flips to the octave grows as the square of the window length, so version 3 lengthened the window from
4.2 to 5.5 mm and thinned the jet from 1.1 to 1.0 mm. The player's verdict: much easier to control. The tone
changed as well: the second harmonic rose from 11 dB below the fundamental to within 2 to 4 dB of it.</p></div></section>
<section class="group"><h2>The voice sections change the timbre</h2>
<div class="prose"><p>A 72 mm section goes between the head and the body. Harmonic levels on a long D5, in dB
relative to the fundamental, median over every frame of each recording:</p></div>
<div class="table-wrap"><table>
<thead><tr><th>recording</th><th class="num">H2</th><th class="num">H3</th><th class="num">H4</th><th class="num">H5</th></tr></thead>
<tbody>{sec_rows}</tbody></table></div>
<div class="prose"><ul>
<li><b>Stub</b>: a closed side branch 45 mm long, a quarter wave at the third harmonic. It removes that harmonic by 13 to 18 dB. The design figure was 19.</li>
<li><b>Bulge</b>: the same air volume as a widening of the bore. It makes the second and third harmonics 4 to 8 dB stronger.</li>
<li><b>Overblowing</b>: Straight and Bulge jump to the octave and then the twelfth. The Stub jumps to the octave and then two octaves, never the twelfth, because its notch sits there.</li>
</ul>
<p>The two recordings of the plain section differ by up to 8 dB from breath alone. That is the floor under any
claim about a section, and the reason the blowing pressure is next to be measured. More on the
<a href="validation.html">validation</a> page.</p></div></section>
<section class="group"><h2>What the simulator found</h2>
<div class="prose"><ul>
<li>The time-domain model fits the plain section's harmonics to 2.9 dB and predicts the Stub's notch.</li>
<li>It predicts the even harmonics of the Stub and Bulge with the wrong sign. Four explanations have been tested and ruled out.</li>
<li>Of the other mechanisms tried in simulation, the player's lips on a printed cup are the surest new voice.</li>
<li>A second voice cannot share the bore through an open slot: a free reed in the wall stops the jet from sounding.</li>
<li>Strands in the airflow, slits and Tesla-valve channels are about 20 dB below the whistle: colours at best.</li>
<li>A side tube fed back to the windway makes the model play two notes at once. This is the most interesting guess, and the least certain.</li>
</ul><p>All of these can be heard in the <a href="sound-lab.html">Sound Lab</a>.</p></div></section>
<section class="group"><h2>What printing taught</h2>
<div class="prose"><ul>
<li>Push-fit joints in PLA want a cone: 0.15 mm clearance at the shoulder, 0.3 mm narrower at the tip. A straight plug at 0.15 mm wedges and needs a hammer.</li>
<li>A block that stops short of its seat turns a whistle into a hiss. The jet has to leave the windway exactly at the window.</li>
<li>Finger holes printed sideways play about 1 mm smaller than drawn, so they are now drawn oversize.</li>
<li>A bridged surface inside the windway sags. The block became a separate part so that every windway wall prints as a vertical face.</li>
<li>The joint recipe does not carry over to small sideways sockets, which is what went wrong in <a href="test-print-1.html">test print 1</a>.</li>
</ul></div></section>
"""
    write("results.html", page("results.html", "Results: Picardo", body,
                               "Measurements of the printed Picardo: tuning, the effect of the voice sections, and "
                               "lessons from printing."))


def _tune_log(path):
    """Note count, worst pitch error (cents) and missed notes from a tunes.play log."""
    worst, n, missed = 0.0, 0, 0
    with open(path) as fh:
        for line in fh:
            parts = line.split()
            if len(parts) >= 8 and parts[7] == "Pa":
                n += 1
                if "wrong regime" in line:
                    missed += 1
                else:
                    worst = max(worst, abs(float(parts[5])))
    return n, worst, missed


def simulators():
    tunes_out = os.path.join(ROOT, "tunes", "out")
    names = {"straight": "Straight", "stub": "Stub", "bulge": "Bulge"}
    tune_items = []
    for sec, label in names.items():
        wav = os.path.join(tunes_out, f"ode_to_joy_v3_{sec}.wav")
        log = os.path.join(tunes_out, f"ode_to_joy_v3_{sec}.log")
        if os.path.exists(wav) and os.path.exists(log):
            n, worst, missed = _tune_log(log)
            txt = (f"{label} section: {n} notes, all in the intended register, worst pitch error {worst:.0f} cents."
                   if not missed else f"{label} section: {missed} of {n} notes fell to the wrong register.")
            tune_items.append(f'<article class="item">{audio(mp3(wav, f"ode_{sec}.mp3"))}'
                              f'<p class="note">{html.escape(txt)}</p></article>')
    d5_items = []
    for sec, label in names.items():
        wav = os.path.join(OUT, f"model_v3_lowpass_{sec}_D5.wav")
        if os.path.exists(wav):
            d5_items.append(f'<article class="item">{audio(mp3(wav, f"model_D5_{sec}.mp3"))}'
                            f'<p class="note">{label}: the model\'s D5 at the fitted blowing pressure.</p></article>')
    with open(os.path.join(ROOT, "design", "calibration_v3.json")) as fh:
        cal = json.load(fh)
    body = f"""
<header class="intro">
  <span class="eyebrow">Three models, each checked against the one before</span>
  <h1>Simulators</h1>
  <p>The instrument is designed in software before it is printed. Three programs do the work, from a fast model
  of the pipe to a synthesizer that plays tunes on a geometry that may not exist yet. All are plain Python.</p>
</header>
<section class="group"><h2>1. The bore model: where the notes are</h2>
<div class="prose"><p>A one-dimensional transfer-matrix model of the air column. The bore is a chain of short lossy
cylinders; each tone hole, side branch or widening is a small matrix in the chain; the open ends radiate. The
product gives the input impedance at the window, and the notes are where the pipe and the mouth resonate
together.</p>
<ul>
<li>It runs in milliseconds, so it can search: it placed the six finger holes for a D major scale.</li>
<li>It was calibrated on the first recorded scale. Version 3, designed from it, played within 17 cents rms of the prediction as printed ({cal["mouth_only_rms_cents"]:.0f} after refitting the mouth correction).</li>
<li>It designed the Stub: a closed branch a quarter wavelength long at the harmonic to be removed.</li>
<li>Its limit: it knows which notes a pipe offers, not how loud each harmonic will be.</li>
</ul></div></section>
<section class="group"><h2>2. The synthesizer: what it sounds like</h2>
<div class="prose"><p>A time-domain physical model that turns geometry and blowing pressure into sound. The pipe
comes from the bore model, as a reflection function. The source is the standard jet-drive model of a flue: the
jet crosses the window, the sound in the pipe deflects it, and the deflected jet drives the pipe.</p>
<p>It is modular. Each part (jet, reed, lips, cavity, branch, feedback tube) is a small element that answers one
question each sample: what pressure for what flow. Linear parts combine like circuit elements, so any network
of them reduces to one line, and the nonlinear source solves one equation against it. New mechanisms plug in
without rewriting the rest.</p>
<p>The same note, D5, on the three voice sections:</p></div>
{''.join(d5_items)}
<div class="prose"><p>Trust it for pitch, registers and where a notch falls. Do not yet trust its tone colour
on a modified bore: see <a href="validation.html">validation</a>. The other sources it can drive are in the
<a href="sound-lab.html">Sound Lab</a>.</p></div></section>
<section class="group"><h2>3. The tune player: can the instrument play it</h2>
<div class="prose"><p>The tune player gives the synthesizer a score. Each note is fingered as on the real whistle
and blown at a pressure for its register, raised step by step until the note speaks. The pitch of every rendered
note is measured, so a note that falls to the wrong register is reported and not hidden.</p>
<p>The opening of Beethoven's Ode to Joy on the model of the printed version 3, with each voice section:</p></div>
{''.join(tune_items)}
<div class="prose"><p>What it has predicted so far, still to be checked on the instrument:</p><ul>
<li>The second octave needs about three times the blowing pressure of the first, as on any whistle.</li>
<li>The top two notes of the range, C sharp 7 and D7, will not speak at any pressure tried.</li>
<li>With the Stub fitted, three notes near the top of the first octave play 60 to 90 cents flat.</li>
<li>The Stub cannot hold the A in the second octave. Its notch is tuned to exactly that frequency.</li>
</ul></div></section>
<section class="group"><h2>Running them</h2>
<div class="prose"><p>From the project folder, with numpy and matplotlib installed:</p></div>
<pre>python sim/bore1d.py design --mouth-corr 27        # place the holes
python -m synth render synth/instruments/v3_straight.json --pressure 700 --out d5.wav
python -m synth.validate --head v3                  # fit on Straight, predict Stub and Bulge
python -m tunes.play tunes/ode_to_joy.json synth/instruments/v3_stub.json ode.wav</pre>
<div class="prose"><p>The source is not public yet. An in-browser version of the bore model, where a fingering
shows its pitch, is on the list.</p></div></section>
"""
    write("simulators.html", page("simulators.html", "Simulators: Picardo", body,
                                  "The Picardo's simulators: a transfer-matrix bore model, a modular time-domain "
                                  "synthesizer and a tune player."))


def sound_lab():
    gal = os.path.join(OUT, "gallery")
    with open(os.path.join(gal, "manifest.json")) as fh:
        manifest = json.load(fh)
    for name, m in manifest.items():
        m = dict(m)
        m["file"] = mp3(os.path.join(gal, m["file"]), f"{name}.mp3")
        manifest[name] = m
    groups = []
    for title, sub, names in gallery_page.GROUPS:
        items = "".join(gallery_page.entry(n, manifest[n]) for n in names if n in manifest)
        groups.append(f'<section class="group"><h2>{html.escape(title)}</h2><p>{html.escape(sub)}</p>{items}</section>')
    findings = "".join(f'<div class="finding"><b>{html.escape(a)}</b><p>{html.escape(b)}</p></div>'
                       for a, b in gallery_page.FINDINGS)
    body = f"""
<header class="intro">
  <span class="eyebrow">The mechanism catalogue, computed</span>
  <h1>Sound Lab</h1>
  <p>Every sound here is computed, not recorded: the time-domain model of the printed v3 instrument (13.5 mm
  bore, D5 at 590 Hz), driven by one mechanism at a time. Each clip is normalised for listening; the bar shows
  its true level at a microphone 0.4 m away.</p>
  <p>Only the flue jet on the bore has been compared with recordings. Everything else is the model's opinion,
  graded by how far the physics behind it can be trusted.</p>
  <div class="legend"><span><span class="chip m">M</span> measured here</span>
    <span><span class="chip s">S</span> standard physics, never printed here</span>
    <span><span class="chip x">X</span> speculative</span></div>
</header>
<section class="group"><h2>What the sounds showed</h2><div class="findings">{findings}</div></section>
{''.join(groups)}
<p class="scale-note">Level bars run from 40 to 100 dB SPL.</p>
"""
    write("sound-lab.html", page("sound-lab.html", "Sound Lab: Picardo", body,
                                 "Computed sounds of every mechanism in the Picardo catalogue, graded."))


V3_TABLE = [("v3 Straight (first video)", 1126, [-3.9, -6.0, -15.5, -22.6, -26.4]),
            ("v3 Straight (last video)", 352, [-1.7, -10.9, -23.7, -22.4, -32.6]),
            ("v3 Stub", 874, [-2.1, -24.0, -9.1, -25.1, -26.2]),
            ("v3 Bulge", 792, [1.8, -3.4, -13.6, -28.9, -25.3]),
            ("v2 Straight, for comparison", 723, [-11.3, -27.2, -29.0, -27.1, -26.9])]


def validation():
    rows = "".join(f'<tr><td>{html.escape(n)}</td><td class="num">{k}</td>'
                   + "".join(f'<td class="num">{v:+.1f}</td>' for v in h) + "</tr>" for n, k, h in V3_TABLE)
    body = f"""
<header class="intro">
  <span class="eyebrow">Decision 4: fit on the Straight, predict the rest</span>
  <h1>Validation</h1>
  <p>The test the simulator has to pass: fit the jet's free constants on the Straight section alone, then
  predict the Stub and the Bulge without refitting, to about 5 dB on harmonics 1 to 5. It has not passed yet.</p>
</header>
<section class="group"><h2>What v3 sounds like</h2>
<div class="prose"><p>Median over all first-register D5 frames of each recording, in dB relative to the fundamental.
The two Straight videos differ by up to 8 dB: that spread, from breath and player within one session, is the
floor for any difference between sections.</p></div>
<div class="table-wrap"><table>
<thead><tr><th>recording</th><th class="num">frames</th><th class="num">H2</th><th class="num">H3</th>
<th class="num">H4</th><th class="num">H5</th><th class="num">H6</th></tr></thead>
<tbody>{rows}</tbody></table></div>
<div class="prose"><ul>
<li>The Stub's notch at the third harmonic is plain: 13 to 18 dB below the Straight's (the design said 19).</li>
<li>The Stub's fourth harmonic is 6 to 15 dB above the Straight's, which the passive model does not predict.</li>
<li>The Bulge is brighter than the Straight at H2 and H3 by 4 to 8 dB.</li>
<li>Straight and Bulge overblow to the octave and the twelfth; the Stub to the octave and D7, never the twelfth.</li>
</ul></div></section>
<section class="group"><h2>The model against the recordings</h2>
<figure><img src="img/validation_D5_v3.png" alt="Three panels of harmonic level against harmonic number for Straight, Stub and Bulge: measured medians with quartiles in blue, the model in orange" width="1700" height="560">
<figcaption>Recordings (blue, median and quartiles, every frame as a dot) and the jet-drive model (orange, best fit
on the Straight; shaded, the fits within 1.5 dB of it). Straight fitted to 2.9 dB rms; Stub and Bulge predicted.</figcaption></figure>
<div class="prose">
<p>The Stub's missing third harmonic is the model's surest prediction, and it holds. The even harmonics do not:
inserting either section lowers the model's H2 and H4, while the recordings raise them.</p>
<p>Ruled out so far, each by a direct test: the vortex loss at the window, the jet's convection speed, a jet whose
response falls at the harmonics, and separation loss at the section's junction (its physical size changes the
harmonics by 0.2 dB). Still open: the blowing pressure, which has not been measured (a water manometer would
settle it), and the near field of the head.</p>
</div></section>
"""
    write("validation.html", page("validation.html", "Validation: Picardo", body,
                                  "The Picardo simulator against recordings of the printed v3 instrument."))


def _note(f):
    sys.path.insert(0, ROOT)
    from synth.testprint import note_name
    return note_name(f)


def test_print_1():
    tp = os.path.join(OUT, "testprint")
    with open(os.path.join(tp, "cups.json")) as fh:
        cups = json.load(fh)
    with open(os.path.join(tp, "feedback.json")) as fh:
        fb = json.load(fh)
    # cups: D fingering on section A + body, first three peaks, and the glide
    cup_rows = []
    for name, r in cups.items():
        c = r["cup"]
        pk = r["fingerings"]["section_A+body"]["D5"][:3]
        cells = "".join(f'<td class="num">{f:.0f} Hz</td><td>{html.escape(_note(f))}</td>' for f, _ in pk)
        cup_rows.append(f'<tr><td>{name}</td><td class="num">{c["rim_d_mm"]:.0f} mm</td>'
                        f'<td class="num">{c["throat_d_mm"]:.1f} mm</td><td class="num">{c["cup_vol_cm3"]:.2f}</td>'
                        f'{cells}</tr>')
    # section D, x = 57 mm, 1000 Pa: the jet model's note by tube length, with the passive first resonances
    passive = {r["length_mm"]: r for r in fb["passive"]["rows"] if r["x_mm"] == 57.0}
    f_plain = fb["passive"]["plain"][0][0]
    jet = sorted((r for r in fb["jet"] if r["x_mm"] == 57.0 and r["end"] == "closed" and not r["gain"]
                  and r["p_pa"] == 1000.0), key=lambda r: r["length_mm"])
    d_rows = []
    for r in jet:
        g = r["regime"]
        if g["kind"] == "single":
            what = f'{g["f0"]:.0f} Hz ({html.escape(g["note"])})'
            cents = f'{1200 * math.log2(g["f0"] / f_plain):+.0f}'
        else:
            what = f'two voices: {g["f_low"]:.0f} and {g["f_other"]:.0f} Hz'
            cents = "&ndash;"
        pas = passive.get(r["length_mm"])
        p_txt = ", ".join(f"{f:.0f}" for f, _ in pas["minima"][:2]) if pas else ""
        d_rows.append(f'<tr><td class="num">{r["length_mm"]:.0f} mm</td><td class="num">{p_txt}</td>'
                      f'<td>{what}</td><td class="num">{cents}</td><td class="num">{r["db_spl"]:.0f}</td></tr>')
    clips = [(os.path.join(tp, "lips_glide_small.wav"), "lips_glide_small.mp3",
              "Small cup, D fingering: the lips glide from slack to tight"),
             (os.path.join(tp, "lips_scale_small.wav"), "lips_scale_small.mp3",
              "Small cup: the seven fingerings on the low register, then the next one up")]
    for length in (60, 110, 130, 160, 200, 240):
        src = os.path.join(tp, f"feedback_x57_L{length}_closed_g0.0.wav")
        if os.path.exists(src):
            clips.append((src, f"sectionD_L{length}.mp3", f"Section D, tube pinched at {length} mm, 1000 Pa"))
    plain = os.path.join(tp, "feedback_plain.wav")
    if os.path.exists(plain):
        clips.insert(2, (plain, "sectionD_plain.mp3", "The plain Straight at 1000 Pa, for comparison"))
    players = "".join(f'<article class="item">{audio(mp3(s, d))}<p class="note">{html.escape(t)}</p></article>'
                      for s, d, t in clips)
    body = f"""
<header class="intro">
  <span class="eyebrow">Predictions written 1 November 2026, before printing</span>
  <h1>Test print 1</h1>
  <p>Two new mechanisms, tested on the printed v3 body before anything is designed around them: the player's lips
  on a printed cup mouthpiece, and a closed side tube on a voice section whose length the player sets by pinching
  it. Both use the v3 joint, so they printed on one plate.</p>
  <p><span class="status">status</span> Printed 2 November. The parts do not fit well yet: the side port's socket
  came out undersize and its lower edge malformed, and the main joints are tight. They are being reworked before
  the recordings that will score these predictions.</p>
</header>
<figure><img src="img/testprint_1_cut.png" alt="Cut-away view of the plate: two cup mouthpieces with throat and conical backbore, section D with its side port, and the plug" width="1600" height="900">
<figcaption>Cut views from the part model: the small and wide cups (cup, throat, backbore, socket), section D with
its side port, and the plug that turns it back into a plain section.</figcaption></figure>
<section class="group"><h2>Cup mouthpieces: a cylindrical cornett in D</h2>
<div class="prose"><p>With the lips closing the top, the body plays as a closed-open cylinder: odd modes, a first
register about a seventh below the whistle's note, finger holes working as on a cornett. Impedance peaks
the lips can lock to, D fingering, cup on section A and body:</p></div>
<div class="table-wrap"><table>
<thead><tr><th>cup</th><th class="num">rim</th><th class="num">throat</th><th class="num">cm&sup3;</th>
<th class="num">mode 1</th><th></th><th class="num">mode 2</th><th></th><th class="num">mode 3</th><th></th></tr></thead>
<tbody>{''.join(cup_rows)}</tbody></table></div>
<div class="prose"><p>The prediction to test: the first register is not a slot. Its pitch follows the lips continuously
from about 150 Hz up to the first peak, like a trombone's pedal notes. Modes 2 and 3 are slots that hold over a
wide range of lip tension (about 885 to 955 Hz, and about 1550 Hz).</p></div></section>
<section class="group"><h2>Section D: a side tube as a lever</h2>
<div class="prose"><p>A 4 mm tube leaves the bore 57 mm from the labium; a silicone tube pushed into its socket is
closed wherever the player pinches it. As the closed length passes the length whose quarter-wave resonance is
D5, the bore's first mode splits in two. The passive acoustics (standard physics) gives the split; what the jet
does with it (the note column) is the model's guess, graded speculative.</p></div>
<div class="table-wrap"><table>
<thead><tr><th class="num">pinched at</th><th class="num">passive modes (Hz)</th><th>note, jet model, 1000 Pa</th>
<th class="num">cents re D5</th><th class="num">dB SPL</th></tr></thead>
<tbody>{''.join(d_rows)}</tbody></table></div>
<div class="prose"><ul>
<li>Up to about 110 mm the note flattens, by up to 50 cents.</li>
<li>From 130 to 160 mm the note weakens by about 20 dB and breaks: octave jumps or two voices at once.</li>
<li>From 180 to 240 mm it sits 30 to 70 cents sharp, falling back toward D5 as the tube lengthens.</li>
<li>Control: the section with its plug in should sound like the Straight.</li>
</ul></div></section>
<section class="group"><h2>Listen to the predictions</h2>{players}</section>
"""
    write("test-print-1.html", page("test-print-1.html", "Test print 1: Picardo", body,
                                    "Cup mouthpieces and a pinched side tube for the Picardo, with predictions "
                                    "made before printing."))


def main():
    os.makedirs(os.path.join(DOCS, "audio"), exist_ok=True)
    os.makedirs(os.path.join(DOCS, "img"), exist_ok=True)
    for dst, src in IMAGES.items():
        shutil.copy2(src, os.path.join(DOCS, "img", dst))
    open(os.path.join(DOCS, ".nojekyll"), "w").close()
    home()
    results()
    simulators()
    sound_lab()
    validation()
    test_print_1()
    total = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(DOCS) for f in fs)
    print(f"wrote {DOCS} ({total / 1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
