"""web/build.py: the DigitalSynth website, a static site written to docs/
(the folder GitHub Pages serves once the repository is public, or private
on a paid plan).

    python -m web.build          tmviz env; MP3s made with ffmpeg from the SymbolicTM env

Pages:
    index.html          what the instrument is, where it stands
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
PARTS = r"D:\OneDrive\work\Org\Forman\3DParts"
FFMPEG = os.environ.get("FFMPEG", r"C:\Users\User\.conda\envs\SymbolicTM\Library\bin\ffmpeg.exe")

IMAGES = {
    "recorder_set.png": os.path.join(PARTS, "recorder_set", "recorder_set.blender.png"),
    "testprint_1_cut.png": os.path.join(PARTS, "testprint_1", "testprint_1_cut.png"),
    "validation_D5_v3.png": os.path.join(OUT, "validation_D5_v3.png"),
}

NAV = [("index.html", "Home"), ("sound-lab.html", "Sound Lab"), ("validation.html", "Validation"),
       ("test-print-1.html", "Test print 1")]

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
<nav class="site-nav" aria-label="Site"><a class="brand" href="index.html">DigitalSynth</a>{nav}</nav>
{body}
<footer><p>DigitalSynth: a 3D-printed wind instrument designed with a physical-model simulator. Generated by
<code>python -m web.build</code> from the repository's own outputs.</p></footer>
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
  <h1>DigitalSynth</h1>
  <p>A 3D-printed fipple flute, somewhere between a recorder and an acoustic metamaterial, played with lungs and
  fingers and nothing else. A jet of breath drives a printed bore; voice sections between the head and the body
  change the note's timbre, and the finger holes pick its pitch. Digital because the digits do the choosing.</p>
  <p>The design loop: a physical-model simulator proposes geometry, a tool-changing printer makes it, a phone
  records it, and the recordings judge the simulator. The project is built with AI, and it sets a human player
  the challenge of mastering what comes out.</p>
</header>
<figure><img src="img/recorder_set.png" alt="Render of the printed recorder set on the bed: body, head and three voice sections joined by snap-off struts" width="800" height="450">
<figcaption>The v3 set as printed in one job: head, body and three voice sections (Straight, Stub, Bulge), held by struts that snap off.</figcaption></figure>
<section class="group"><h2>Where it stands</h2>
<ol class="timeline">
  <li><span class="when">Oct 2026</span><span>A baseline recorder in D, designed with a 1D transfer-matrix model of the bore, printed and tuned.</span></li>
  <li><span class="when">Oct 2026</span><span>Three voice sections between head and body: a plain Straight, a Stub (a side branch tuned to notch the third harmonic) and a Bulge. Recorded on heads v2 and v3.</span></li>
  <li><span class="when">1 Nov 2026</span><span>A modular time-domain synthesizer of the instrument. It fits the Straight within 3 dB but predicts the Stub's and Bulge's even harmonics with the wrong sign: the open problem.</span></li>
  <li><span class="when">1 Nov 2026</span><span>The rest of a mechanism catalogue (lips, reeds, free reeds, strands, films, feedback tubes) built as modules and rendered as sound.</span></li>
  <li><span class="when">2 Nov 2026</span><span>Test print 1: two cup mouthpieces for the lips and a section with a side tube whose length the player pinches. Printed; the fits need rework before recording.</span></li>
</ol></section>
<section class="group"><h2>The design principle</h2>
<div class="prose"><p>One material and the player's skill first: a clever shape in PLA that a musician has to learn to play.
Other simple materials (a silicone tube, a metal reed) are allowed where the physics needs them. No electronics.</p></div></section>
<section class="group"><h2>Pages</h2><div class="cards">
  <a class="card" href="sound-lab.html"><b>Sound Lab</b><span>Every mechanism in the catalogue, computed and graded by how far its physics can be trusted.</span></a>
  <a class="card" href="validation.html"><b>Validation</b><span>The v3 recordings against the model: what it gets right, and the disagreement still unexplained.</span></a>
  <a class="card" href="test-print-1.html"><b>Test print 1</b><span>Cups for the lips and a pinched side tube, with the predictions written before printing.</span></a>
</div></section>
"""
    write("index.html", page("index.html", "DigitalSynth", body,
                             "A 3D-printed wind instrument whose voices are chosen by the fingers, designed with a "
                             "physical-model simulator."))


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
    write("sound-lab.html", page("sound-lab.html", "Sound Lab: DigitalSynth", body,
                                 "Computed sounds of every mechanism in the DigitalSynth catalogue, graded."))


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
    write("validation.html", page("validation.html", "Validation: DigitalSynth", body,
                                  "The DigitalSynth simulator against recordings of the printed v3 instrument."))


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
    write("test-print-1.html", page("test-print-1.html", "Test print 1: DigitalSynth", body,
                                    "Cup mouthpieces and a pinched side tube for the DigitalSynth, with predictions "
                                    "made before printing."))


def main():
    os.makedirs(os.path.join(DOCS, "audio"), exist_ok=True)
    os.makedirs(os.path.join(DOCS, "img"), exist_ok=True)
    for dst, src in IMAGES.items():
        shutil.copy2(src, os.path.join(DOCS, "img", dst))
    open(os.path.join(DOCS, ".nojekyll"), "w").close()
    home()
    sound_lab()
    validation()
    test_print_1()
    total = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(DOCS) for f in fs)
    print(f"wrote {DOCS} ({total / 1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
