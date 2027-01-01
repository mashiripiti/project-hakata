"""Examines whether a throw could have been selected from many. The answers are unknown on the day of the throw, but the estimates of the crowd are known.
A throw selected for a low expected score would agree with those estimates, or lie near the middle intervals, more closely than chance allows. No part of the decision on H0.
Run on the day of the throw:  python3 envelope_check.py PACKAGE_FOLDER      (needs locked/picked.json and locked/throw.json)
Test with simulated throws:     python3 envelope_check.py PACKAGE_FOLDER --simulate"""
import json, sys
import numpy as np
root = sys.argv[1]; g = np.random.default_rng(20270101); DRAWS = 99999
b = json.load(open(root + "/bank/binary.json")); c = np.array([float(q["estimate"]) for q in b]); n = len(c)
def crowd(R, cc): p = (2 * R - 1) / 32; return ((p - cc) ** 2 + cc * (1 - cc)).mean(-1)   # expected Brier score if the crowd's estimates were true probabilities
def middle(R): return np.abs(R - 8.5).mean(-1)                                           # small if the readings lie near the last known value
def null(f, k, *a): return np.concatenate([f(g.integers(1, 17, (1000, k)), *a) for _ in range(DRAWS // 1000 + 1)])[:DRAWS]
def p(x, ref): return (1 + (ref <= x).sum()) / (len(ref) + 1)
A, B = null(crowd, n, c), null(middle, 300)
if "--simulate" in sys.argv:
    print(f"questions {n}; by chance: agreement with the crowd {A.mean():.4f} +- {A.std():.4f}")
    for m in (1, 10, 50, 160, 1000):
        rej, flag = [], []
        for _ in range(3000):
            R = g.integers(1, 17, (m, n)); s = crowd(R, c); best = R[s.argmin()]; a = g.random(n) < c      # the best of m throws is selected
            pr = (2 * best - 1) / 32; score = ((pr - a) ** 2).mean(); ref = ((((2 * np.arange(1, 17) - 1) / 32)[:, None] - a) ** 2)
            mu, sd = ref.mean(0).mean(), np.sqrt(ref.var(0).sum()) / n
            rej.append((score - mu) / sd < -2.576); flag.append(p(s.min(), A) <= 0.01)
        print(f"best of {m:5d} throws: second test rejects H0 falsely in {np.mean(rej):.3f}; p of this examination at most 0.01 in {np.mean(flag):.3f}")
else:
    pick = json.load(open(root + "/locked/picked.json")); falls = [x["band"] for x in json.load(open(root + "/locked/throw.json"))["falls"]]
    for name, R in (("quantum throw", falls), ("control arm", pick["control"])):
        R = np.array(R); k = len(pick["numbers"]); cc = c[np.array(pick["yesno"]) - 1]
        print(f"{name}: agreement with the crowd {crowd(R[k:], cc):.4f}, p = {p(crowd(R[k:], cc), A):.4f}; distance from the middle {middle(R[:k]):.3f}, p = {p(middle(R[:k]), B):.4f}")
