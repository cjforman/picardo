"""Fit the notes heard in the YouTube recorder video to the six-hole D whistle:
for each section and each transposition, how much playing time falls on notes
the whistle lacks (outside D major + C natural) or outside D5..B6."""
import sys
NAMES = ['C','C#','D','Eb','E','F','F#','G','Ab','A','Bb','B']
def midi(n):
    return 12 * (int(n[-1]) + 1) + NAMES.index(n[:-1])
def name(m):
    return f"{NAMES[m % 12]}{m // 12 - 1}"
RAW = """3.25 Bb6 1.49 | 4.74 F6 2.00 | 6.74 Ab6 1.45 | 8.20 C6 3.0 | 11.27 Bb5 1.15 | 12.47 F5 1.57 | 14.05 Ab5 1.25 | 15.37 C5 3.49 |
20.10 F5 1.07 | 21.21 Bb5 0.26 | 21.51 Eb6 1.96 | 23.47 D6 0.47 | 23.94 Bb5 0.26 | 24.24 G5 0.34 | 24.58 C6 0.43 | 25.01 F6 3.33 |
28.94 F5 0.68 | 29.62 Bb5 0.30 | 29.92 Eb6 1.66 | 31.59 D6 0.46 | 32.06 Bb5 0.29 | 32.35 G5 0.34 | 32.70 C6 0.38 | 33.08 F6 2.60 | 36.07 F6 0.29 | 36.37 Ab6 2.42 |
39.35 F5 0.64 | 39.99 Bb5 0.21 | 40.21 D6 0.21 | 40.42 C6 0.68 | 41.10 Ab5 0.17 | 41.27 G6 0.30 | 41.61 F6 1.28 | 42.94 Bb5 0.12 | 43.07 Eb6 0.21 | 43.28 F6 0.21 | 43.49 G6 0.21 | 43.71 Eb6 0.16 | 43.88 F6 0.59 | 44.47 Eb6 0.51 | 44.99 D6 0.76 | 45.75 Bb5 0.17 | 45.93 D6 0.21 | 46.14 C6 1.36 |
47.50 A5 0.21 | 47.72 C6 0.25 | 47.97 G6 0.30 | 48.27 A6 1.15 | 49.42 F#6 0.68 | 50.45 B6 0.25 | 50.70 A6 1.07 | 51.77 F#6 0.81 | 52.97 A6 0.46 | 53.43 B6 0.51 | 54.03 C7 0.38 | 54.46 B6 0.55 | 55.06 A6 0.16 | 55.23 D6 0.16 | 55.57 D7 0.12 | 55.70 G6 1.02 |
57.15 F5 0.60 | 57.75 Bb5 0.17 | 57.92 D6 0.25 | 58.18 C6 0.63 | 58.99 G6 0.25 | 59.24 F6 1.02 | 60.39 Bb5 0.17 | 60.74 F6 0.25 | 60.99 G6 0.21 | 61.21 Eb6 0.16 | 61.38 F6 0.55 | 61.93 Eb6 0.51 | 62.44 D6 0.73 | 63.21 Bb5 0.17 | 63.39 D6 0.29 | 63.69 C6 1.02 |
64.75 Ab5 0.13 | 64.88 C6 0.21 | 65.10 C#6 0.21 | 65.35 Eb6 0.21 | 65.57 C#6 0.21 | 65.78 C6 0.17 | 65.95 F#6 1.15 | 67.10 Eb6 0.72 | 67.95 B5 0.22 | 68.17 Ab6 0.17 | 68.38 F#6 1.07 | 69.49 Eb6 0.89 | 70.60 F#6 0.59 | 71.20 Ab6 0.55 | 71.75 A6 0.47 | 72.22 Ab6 0.51 | 72.73 F#6 0.21 | 73.07 F#6 0.26 | 73.33 E6 0.89 | 74.23 C#6 0.25 | 74.48 F#6 0.34 |
75.04 E6 0.85 | 75.89 C6 0.21 | 76.10 D6 0.68 | 76.96 F#6 0.21 | 77.17 E6 0.34 | 77.51 C6 0.22 | 77.73 D6 0.59 | 78.45 C6 0.21 | 78.67 A5 0.16 | 78.84 C6 0.21 | 79.05 A5 0.13 | 79.18 C6 0.17 | 79.35 E6 0.42 | 79.95 F#6 0.46 | 80.42 G6 0.46 | 80.97 F6 0.60 | 81.57 E6 0.25 | 81.82 C6 0.21 | 82.04 D6 0.77 | 82.98 A6 0.34 | 83.32 D7 0.30 |
83.92 D5 0.38 | 84.39 D5 0.16 | 84.56 G5 0.21 | 84.77 B5 0.21 | 84.98 A5 0.77 | 85.92 E6 0.21 | 86.14 D6 1.15 | 87.42 G5 0.16 | 87.59 C6 0.16 | 87.76 D6 0.25 | 88.01 E6 0.21 | 88.23 C6 0.16 | 88.40 D6 0.55 | 88.95 E6 0.47 | 89.42 F6 0.55 | 90.02 Eb6 0.30 | 90.32 D6 0.17 | 90.62 G6 1.36 | 92.20 F6 0.42 | 92.62 Eb6 0.26 | 92.97 G6 0.42 | 93.52 G5 0.85"""
notes = [(float(a), midi(b), float(c)) for a, b, c in (x.split() for x in RAW.replace("\n", " ").split("|") if x.strip())]
SECTIONS = [("intro", 0, 19), ("fanfare", 19, 39), ("theme 1", 39, 47.2), ("bridge", 47.2, 57), ("theme 2", 57, 64.5),
            ("B section", 64.5, 74.9), ("D section", 74.9, 83.8), ("coda", 83.8, 99)]
OK = {2, 4, 6, 7, 9, 11, 1, 0}          # D E F# G A B C# and C natural
LO, HI = midi("D5"), midi("B6")
def cost(seg, s):
    bad_pc = sum(d for t, m, d in seg if (m + s) % 12 not in OK)
    c7 = sum(d for t, m, d in seg if (m + s) % 12 == 0 and m + s > midi("C6"))     # C natural only in the low octave
    rng = sum(d for t, m, d in seg if not LO <= m + s <= HI)
    return bad_pc + c7, rng
tot = sum(d for _, _, d in notes)
print("whole piece, seconds on missing notes / out of range, by transposition (semitones):")
for s in range(-7, 8):
    b, r = cost(notes, s)
    print(f"  {s:+d}: missing {b:5.1f} s, out of range {r:5.1f} s   (of {tot:.0f} s)")
print()
for nm, a, b in SECTIONS:
    seg = [n for n in notes if a <= n[0] < b]
    lo, hi = min(m for _, m, _ in seg), max(m for _, m, _ in seg)
    row = []
    for s in range(-9, 10):
        bp, r = cost(seg, s)
        row.append((bp + r, s, bp, r))
    row.sort()
    print(f"{nm:10s} {name(lo)}..{name(hi)}  best:", ", ".join(f"{s:+d} (miss {bp:.1f}, range {r:.1f})" for _, s, bp, r in row[:4]))
if len(sys.argv) > 1:
    plan = dict(p.split("=") for p in sys.argv[1].split(","))
    for nm, a, b in SECTIONS:
        s = int(plan.get(nm.replace(" ", "_"), plan.get("all", 0)))
        seg = [n for n in notes if a <= n[0] < b]
        print(f"\n{nm} ({s:+d}):")
        print("  " + "  ".join(f"{name(m + s)}{'*' if (m + s) % 12 not in OK or not LO <= m + s <= HI else ''}({d:.1f})" for t, m, d in seg))
