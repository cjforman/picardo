"""compare_sections.py: overlay the average spectrum of the same note on
several recordings (one per voice section), and tabulate harmonic levels.

    python analysis/compare_sections.py --out out.png "Straight:REC.wav:t0-t1" "Stub:REC.wav:t0-t1" ...
"""
import sys
import numpy as np
from spectrum import read_wav, average_spectrum, hps_f0, harmonics_db, frame_spectrum


def main(argv):
    out = argv[argv.index("--out") + 1]
    specs = [a for a in argv if a.count(":") >= 2 and a != out]
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(12, 5))
    print("section        f0 Hz | harmonics 1..8 dB (absolute, mean spectrum)")
    for label, path, rng in (s.rsplit(":", 1)[:1] + [None] and [s.split(":", 1)[0]] + s.split(":", 1)[1].rsplit(":", 1) for s in specs):
        t0, t1 = (float(v) for v in rng.split("-"))
        x, sr = read_wav(path)
        freqs, db = average_spectrum(x, sr, t0, t1)
        lin = 10 ** (db / 20)
        f0 = hps_f0(freqs, lin)
        h, ref = harmonics_db(freqs, lin, f0)
        m = freqs <= 6000
        ax.plot(freqs[m], db[m] - db[m].max(), lw=0.9, label=f"{label}  f0 {f0:.0f} Hz")
        print(f"{label:12s} {f0:8.1f} | " + " ".join(f"{ref + v:6.1f}" for v in h))
    ax.set_xlabel("Hz")
    ax.set_ylabel("dB re the strongest peak")
    ax.set_ylim(-70, 5)
    ax.grid(alpha=0.3)
    ax.legend()
    ax.set_title("all holes closed (D5), long steady note, mean spectrum")
    fig.tight_layout()
    fig.savefig(out, dpi=110)
    print("wrote", out)


if __name__ == "__main__":
    main(sys.argv[1:])
