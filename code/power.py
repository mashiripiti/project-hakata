"""The power of both tests, section 8 of RULES.md.   python3 power.py      writes results/power.csv and results/power_yesno.csv
First test. Exact alternative: a reading is the observed interval with probability h; the other fifteen are equally likely. Graded alternative: a reading at distance d from the observed interval
has probability proportional to exp(-d/s), with s set so that the hit probability is h. Grouped alternative: as the exact one, but the questions form 30 groups of ten, and only in half of the groups,
chosen at random, is there any effect, with the hit probability 2h - 1/16. In all three the observations depend on one another: the value of a question is one normal variable common to its group and one
of its own, with the correlation 0.5, and one variable common to all with the correlation 0.2.
Second test. The answers have the probabilities estimated by the platforms. A reading lies on the side of the true answer with probability w, and is otherwise uniform. Seed 2027."""
import csv, json, os
import numpy as np
from scipy import optimize, stats
HERE = os.path.dirname(os.path.abspath(__file__)); D = np.abs(np.subtract.outer(np.arange(16), np.arange(16))); mean = D.mean(1); var = (D ** 2).mean(1) - mean ** 2; EACH, YES = .0025, .005; R = 20000
def exact(h): return np.where(D == 0, h, (1 - h) / 15)
def tilt(s): w = np.exp(-D / s); return w / w.sum(1, keepdims=True)
def graded(h): return exact(h) if h == .0625 else tilt(optimize.brentq(lambda s: np.diag(tilt(s)).mean() - h, .3, 5000))
def needed(n, a): return next(k for k in range(n) if stats.binom.sf(k - 1, n, 1 / 16) <= a)
def observed(g, r, n):
    """Intervals of n dependent observations in r studies."""
    z = np.sqrt(.2) * g.standard_normal((r, 1)) + np.sqrt(.3) * np.repeat(g.standard_normal((r, -(-n // 10))), 10, axis=1)[:, :n] + np.sqrt(.5) * g.standard_normal((r, n)); return np.minimum((stats.norm.cdf(z) * 16).astype(int), 15)
def drawn(g, W, o): c = W.cumsum(1); c[:, -1] = 1; return (g.random(o.shape)[..., None] > c[o]).sum(-1)
def study(g, name, h, n, r):
    o = observed(g, r, n)
    if name != "grouped": f = drawn(g, dict(exact=exact, graded=graded)[name](h), o)
    else: on = np.repeat(g.random((r, -(-n // 10))) < .5, 10, axis=1)[:, :n]; f = np.where(on, drawn(g, exact(2 * h - .0625), o), drawn(g, exact(.0625), o))
    d = np.abs(f - o); a = (d.mean(1) - mean[o].mean(1)) / np.sqrt(var[o].sum(1)) * n < -stats.norm.isf(EACH); b = (d == 0).sum(1) >= needed(n, EACH)
    return float(d.mean()), float(a.mean()), float(b.mean()), float((a | b).mean())
def second(g, w, p, r):
    """Share of r studies in which the second test rejects. The line for the Brier score is set from the normal approximation of its distribution under H0, given the answers."""
    n = len(p); x = (g.random((r, n)) < p).astype(float); u = g.integers(1, 17, (r, n)); side = np.where(x == 1, g.integers(9, 17, (r, n)), g.integers(1, 9, (r, n))); f = np.where(g.random((r, n)) < w, side, u); q = (2 * f - 1) / 32
    s = (((2 * np.arange(1, 17) - 1) / 32) ** 2); sd = np.sqrt((s ** 2).mean() - s.mean() ** 2); return float((((q - x) ** 2).mean(1) < 341 / 1024 - stats.norm.isf(YES) * sd / np.sqrt(n)).mean())
if __name__ == "__main__":
    g = np.random.default_rng(2027); rows = []
    for n in (100, 200, 300):
        k = needed(n, EACH); print(f"n = {n}: {k} hits required (exact size {stats.binom.sf(k - 1, n, 1 / 16):.5f}); mean score about {mean.mean() - stats.norm.isf(EACH) * np.sqrt(var.mean() / n):.2f} or less")
        for name in ("exact", "graded", "grouped"):
            for h in (.0625, .07, .08, .09, .10, .11, .125, .15): rows.append([n, name, h, *(round(v, d) for v, d in zip(study(g, name, h, n, R), (2, 3, 3, 3)))]); print(*rows[-1])
    with open(HERE + "/../results/power.csv", "w", newline="") as f: w = csv.writer(f, lineterminator="\n"); w.writerow(["questions", "alternative", "hit_probability", "mean_score", "power_score", "power_hits", "power"]); w.writerows(rows)
    crowd = np.array([q["estimate"] for q in json.load(open(HERE + "/../bank/binary.json"))]); rows = []
    for n in (150, 200, len(crowd)):
        for v in (0, .05, .1, .15, .2, .25, .3): rows.append([n, v, round(.5 + v / 2, 3), round(second(g, v, g.choice(crowd, n, replace=False), R), 3)]); print(*rows[-1])
    with open(HERE + "/../results/power_yesno.csv", "w", newline="") as f: w = csv.writer(f, lineterminator="\n"); w.writerow(["questions", "share_with_information", "share_on_the_right_side", "power"]); w.writerows(rows)
