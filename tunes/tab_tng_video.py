"""Emit the whistle tab (markdown) and a tunes/play.py score for the YouTube
recorder arrangement, using the per-section transpositions chosen by fit_tng_video.py."""
import json, sys, importlib.util
spec = importlib.util.spec_from_file_location("fit", sys.argv[1]); 
import io, contextlib
fit = importlib.util.module_from_spec(spec)
with contextlib.redirect_stdout(io.StringIO()):
    sys.argv = [sys.argv[0]]; spec.loader.exec_module(fit)
PLAN = {"intro": -1, "fanfare": -1, "theme 1": -1, "bridge": -5, "theme 2": -1, "B section": -2, "D section": -5, "coda": 2}
TITLES = {"intro": "Intro (slow, spacey)", "fanfare": "Fanfare, played twice", "theme 1": "Main theme", "bridge": "Bridge",
          "theme 2": "Main theme again", "B section": "Middle section", "D section": "Build-up", "coda": "Ending"}
SUB = {"Bb5": "A5", "F6": "F#6", "B4": "B5"}          # notes the whistle lacks -> nearest playable
FING = {"D": "XXX XXX", "E": "XXX XXO", "F#": "XXX XOO", "G": "XXX OOO", "A": "XXO OOO", "B": "XOO OOO", "C": "OXX OOO", "C#": "OOO OOO"}
def fing(n):
    if n == "D6": return "OXX XXX"
    f = FING[n[:-1]]
    return f + " h" if fit.midi(n) > fit.midi("D6") else f
md, score, subs = [], [], []
prev_end = None
for nm, a, b in fit.SECTIONS:
    s = PLAN[nm]
    seg = [n for n in fit.notes if a <= n[0] < b]
    md.append(f"\n**{TITLES[nm]}** (video {seg[0][0]:.0f} s to {seg[-1][0] + seg[-1][2]:.0f} s)\n\n| notes (seconds) | fingering |\n|---|---|")
    row = []
    def flush():
        if row:
            md.append("| " + "  ".join(f"{n} ({d:.1f})" for n, d in row) + " | " + ", ".join(fing(n.rstrip('*')) for n, d in row) + " |")
            row.clear()
    for i, (t, m, d) in enumerate(seg):
        n = fit.name(m + s)
        if n in SUB:
            subs.append((nm, n, SUB[n])); n = SUB[n] + "*"
        if prev_end is not None and t - prev_end > 0.12:
            score.append(["-", round(t - prev_end, 2)])
        score.append([n.rstrip("*").replace("Eb", "D#").replace("Ab", "G#").replace("Bb", "A#"), round(d, 2)])
        prev_end = t + d
        row.append((n, d))
        nxt = seg[i + 1][0] if i + 1 < len(seg) else None
        if d >= 0.9 or (nxt is not None and nxt - (t + d) > 0.25) or len(row) >= 7:
            flush()
    flush()
print("\n".join(md))
print("\nsubstitutions:", sorted(set(subs)))
json.dump({"title": "Star Trek TNG theme after DonRock the Imposter's recorder video (youtube BMfkuEfx0OI), each section moved to fit the six-hole D whistle; beat = second",
           "tempo_bpm": 60, "beat": "second", "notes": score}, open(sys.argv[2] if len(sys.argv) > 2 else "score.json", "w"), indent=0)
