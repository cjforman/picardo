"""gallery_page.py: the listening page for synth/out/gallery (manifest.json + WAVs).

    python -m synth.gallery_page        writes synth/out/gallery/index.html

The page refers to the WAVs by relative path, so it is published with them
beside it.
"""
import html
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
GAL = os.path.join(HERE, "out", "gallery")

GROUPS = [
    ("The source we have measured", "A flue jet on the printed v3 bore, the one mechanism compared with recordings.",
     ["sections", "scale", "crescendo"]),
    ("Other sources from the catalogue", "Each drives the same printed body, or sounds on its own.",
     ["lips", "reed", "freereed", "ocarina", "twinjet", "aeolian", "noise"]),
    ("Branches, couplers and two voices", "Things plugged into the bore that change what the source does.",
     ["dizi", "feedback", "lyrebird", "multiphonic"]),
]

FINDINGS = [
    ("Lips are the surest new voice.", "Buzzed into a printed cup mouthpiece, the body becomes a cylindrical "
     "cornett: the lowest register bends with the lips, the upper ones slot. Standard physics, no new material, "
     "all player skill."),
    ("A free reed sings its own pitch, but not in PLA.", "The modelled PLA tongue needs about 1.5 kPa to start, "
     "brass under 0.5 kPa: plastic damps a hundred times more. The self-pitched voice may be the one place a "
     "second material earns its keep."),
    ("Two voices need two filters, or a valve that closes.", "A free reed set into the bore wall leaks the bore's "
     "resonance away through its slot, and when it sounds it takes over the jet. Beside the bore it is a true "
     "second voice."),
    ("Strands and slits are quiet.", "An Aeolian chord sits about 19 dB under the whistle, a hiss port about 20 dB "
     "under. Colour, not voice."),
    ("A Tesla valve does nothing here.", "In a feedback tube its rectification changes the sound by under 0.2 dB "
     "against a plain entrance of the same loss."),
    ("A side tube bends the note, then breaks it.", "A closed tube off the bore flattens D5 while it is short and "
     "sharpens it while it is long; in between, where its quarter-wave meets D5, the note weakens and the jet can "
     "hold two regimes at once. The bend is standard physics, the two voices speculative: test print 1 checks both."),
]

GRADE_CLASS = {"M": "m", "S": "s", "X": "x"}


def grade_chips(grade):
    out = []
    for part in grade.replace("/", " / ").split():
        key = part.strip()[:1]
        if key in GRADE_CLASS and part.strip() in ("M", "S", "X"):
            out.append(f'<span class="chip {GRADE_CLASS[key]}">{key}</span>')
    words = grade
    for k in ("M", "S", "X"):
        words = words.replace(k, "")
    words = words.replace("/", " ").strip(" ,")
    extra = f'<span class="gradenote">{html.escape(grade)}</span>' if words else ""
    return "".join(out) + extra


def level_bar(db):
    lo, hi = 40.0, 100.0
    w = max(0.0, min(1.0, (db - lo) / (hi - lo))) * 100
    return (f'<div class="level" title="{db:.0f} dB SPL at 0.4 m"><div class="track"><div class="fill" '
            f'style="width:{w:.1f}%"></div></div><span class="db">{db:.0f}<small> dB SPL</small></span></div>')


def entry(name, m):
    levels = ""
    if "levels" in m:
        parts = [f"{k.replace('_db_spl', '').replace('_', ' ')} {v:.0f} dB" for k, v in m["levels"].items()]
        levels = f'<p class="levels">True levels at the mic: {html.escape(", ".join(parts))}</p>'
    return f"""
  <article class="item" id="{name}">
    <header class="item-head">
      <h3>{html.escape(m['title'])}</h3>
      <div class="grades">{grade_chips(m['grade'])}</div>
    </header>
    <div class="player">
      <audio controls preload="none" src="{html.escape(m['file'])}"></audio>
      {level_bar(m['db_spl_at_mic'])}
    </div>
    <p class="note">{html.escape(m['note'])}</p>
    {levels}
    <p class="meta">{html.escape(m['file'])} &middot; {m['seconds']:.1f} s</p>
  </article>"""


CSS = """
:root{
  /* layout: one reading column of specimen rows, findings first, a dB scale on every row */
  --bg:#f3f5f4; --panel:#ffffff; --ink:#18232a; --muted:#56656d; --rule:#d5dcdc;
  --accent:#2f6f73; --brass:#a8742a; --m:#2e7d4f; --s:#2f5f9e; --x:#b0661b; --track:#e3e8e8;
  --display:"Familjen Grotesk",system-ui,sans-serif; --body:"Source Serif 4",Georgia,serif;
  --mono:"JetBrains Mono",ui-monospace,monospace;
}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){
  --bg:#11181c; --panel:#18222a; --ink:#e4ecee; --muted:#9aaab2; --rule:#2a3740;
  --accent:#6fb6b8; --brass:#d9a556; --m:#5fbf86; --s:#7aa6e6; --x:#e59a52; --track:#25323b; color-scheme:dark}}
:root[data-theme="dark"]{
  --bg:#11181c; --panel:#18222a; --ink:#e4ecee; --muted:#9aaab2; --rule:#2a3740;
  --accent:#6fb6b8; --brass:#d9a556; --m:#5fbf86; --s:#7aa6e6; --x:#e59a52; --track:#25323b; color-scheme:dark}
body{background:var(--bg); color:var(--ink); font-family:var(--body); font-size:16px; line-height:1.55}
.wrap{max-width:860px; margin:0 auto; padding-block:32px 64px;
  padding-left:max(16px,env(safe-area-inset-left,0px)); padding-right:max(16px,env(safe-area-inset-right,0px));
  display:flex; flex-direction:column; gap:40px}
h1,h2,h3{font-family:var(--display); text-wrap:balance; margin:0}
h1{font-size:2.3rem; letter-spacing:-0.01em; line-height:1.1}
h2{font-size:1.35rem}
h3{font-size:1.06rem; line-height:1.3}
.intro{display:flex; flex-direction:column; gap:12px; max-width:65ch}
.intro p{margin:0; color:var(--muted)}
.eyebrow{font-family:var(--mono); font-size:.75rem; letter-spacing:.08em; text-transform:uppercase; color:var(--accent)}
.legend{display:flex; flex-wrap:wrap; gap:14px; font-size:.9rem; color:var(--muted)}
.legend span{display:inline-flex; align-items:center; gap:6px}
.chip{display:inline-grid; place-items:center; width:1.6em; height:1.6em; border-radius:4px; font-family:var(--mono);
  font-size:.78rem; font-weight:700; color:var(--panel)}
.chip.m{background:var(--m)} .chip.s{background:var(--s)} .chip.x{background:var(--x)}
.gradenote{font-family:var(--mono); font-size:.72rem; color:var(--muted); margin-left:6px}
.findings{display:grid; grid-template-columns:repeat(auto-fit,minmax(240px,1fr)); gap:14px 22px;
  border-top:2px solid var(--ink); padding-top:18px}
.finding{min-width:0}
.finding b{font-family:var(--display); display:block; margin-bottom:2px}
.finding p{margin:0; font-size:.93rem; color:var(--muted)}
section.group{display:flex; flex-direction:column; gap:14px}
.group > p{margin:0; color:var(--muted)}
.item{background:var(--panel); border:1px solid var(--rule); border-radius:6px; padding:16px 18px;
  display:flex; flex-direction:column; gap:10px; min-width:0}
.item-head{display:flex; justify-content:space-between; align-items:flex-start; gap:12px}
.item-head h3{min-width:0}
.grades{display:flex; align-items:center; gap:4px; flex-shrink:0}
.player{display:flex; flex-wrap:wrap; align-items:center; gap:10px 18px}
audio{width:min(100%,360px); height:36px}
.level{display:flex; align-items:center; gap:8px; flex:1 1 180px; min-width:0}
.track{flex:1; height:6px; background:var(--track); border-radius:3px; overflow:hidden; position:relative}
.fill{height:100%; background:var(--brass)}
.db{font-family:var(--mono); font-size:.85rem; font-variant-numeric:tabular-nums; white-space:nowrap}
.db small{color:var(--muted); font-size:.72rem}
.note{margin:0; max-width:70ch}
.levels{margin:0; font-family:var(--mono); font-size:.78rem; color:var(--accent)}
.meta{margin:0; font-family:var(--mono); font-size:.72rem; color:var(--muted)}
.scale-note{font-family:var(--mono); font-size:.75rem; color:var(--muted); margin:0}
footer{color:var(--muted); font-size:.85rem; border-top:1px solid var(--rule); padding-top:14px}
footer p{margin:0 0 6px}
audio:focus-visible,a:focus-visible{outline:2px solid var(--accent); outline-offset:2px}
"""


def page(manifest):
    groups = []
    for title, sub, names in GROUPS:
        items = "".join(entry(n, manifest[n]) for n in names if n in manifest)
        groups.append(f'<section class="group"><h2>{html.escape(title)}</h2><p>{html.escape(sub)}</p>{items}</section>')
    findings = "".join(f'<div class="finding"><b>{html.escape(a)}</b><p>{html.escape(b)}</p></div>' for a, b in FINDINGS)
    return f"""<title>Picardo Sound Lab</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Familjen+Grotesk:wght@500;700&family=JetBrains+Mono:wght@400;700&family=Source+Serif+4:opsz,wght@8..60,400;8..60,600&display=swap">
<style>{CSS}</style>
<div class="wrap">
  <header class="intro">
    <span class="eyebrow">DigitalSynth &middot; picardo simulator &middot; 2026-11-01</span>
    <h1>Picardo Sound Lab</h1>
    <p>Every sound here is computed, not recorded: a time-domain physical model of a 3D-printed wind instrument
    (the v3 head and body, 13.5 mm bore, D5 at 590 Hz), driven by one mechanism from the catalogue at a time.
    Each clip is normalised for listening; the bar shows its true level at a microphone 0.4 m from the window.</p>
    <p>Only the jet on the bore has been compared with recordings, and it predicts the plain bore well but not
    the even harmonics of a modified one. Everything else is the model's opinion, graded by how far the physics
    behind it can be trusted.</p>
    <div class="legend"><span><span class="chip m">M</span> measured here</span>
      <span><span class="chip s">S</span> standard physics, never printed here</span>
      <span><span class="chip x">X</span> speculative</span></div>
  </header>
  <section class="group"><h2>What the sounds showed</h2><div class="findings">{findings}</div></section>
  {''.join(groups)}
  <footer>
    <p>Rendered by <code>python -m synth.gallery</code> in <code>D:\\Source\\DigitalSynth</code>; the equations are in
    <code>notes/synth.md</code>, the mechanisms and their grades in <code>notes/mechanism_catalogue.md</code>.</p>
    <p class="scale-note">Level bars run from 40 to 100 dB SPL.</p>
  </footer>
</div>
"""


def main():
    with open(os.path.join(GAL, "manifest.json")) as fh:
        manifest = json.load(fh)
    path = os.path.join(GAL, "index.html")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(page(manifest))
    print("wrote", path)


if __name__ == "__main__":
    main()
