"""Supplementary analyses, RULES.md, sections 7.8 and 7.10. They have no part in the decision on H0.   python3 extra.py [--rehearsal]      Needs: numpy, scipy
Second test: the readings permuted among the questions, and the measured device probabilities in place of 1/16. Both tests: the effects that a result excludes, and likelihood ratios."""
import csv, json, sys
import numpy as np
from scipy import stats
from bands import HERE, band_of_fall, band_of_value
from read import fall, probability
SEED, N = 2027, 99999
def permuted(p, x, n=N):
    """One-sided p-value of the mean Brier score when the stated probabilities are permuted among the questions. Given the two lists it depends only on the sum of p over the answers yes."""
    g = np.random.default_rng(SEED); c = np.rint(32 * p).astype(int); t = c[x == 1].sum(); return (1 + sum(int(g.permutation(c)[x == 1].sum()) >= t for _ in range(n))) / (1 + n)
def measured(p, x, places, counts, n=N):
    """The same p-value as in the second test, with the sixteen probabilities measured in the test shots, separately for odd and even places."""
    P = np.zeros((2, 16))
    for raw, k in counts.items():
        for odd in (0, 1): P[odd, band_of_fall(*fall(odd, raw)) - 1] += k
    C = (P / P.sum(1, keepdims=True)).cumsum(1)[np.array(places) % 2]; C[:, -1] = 1; g = np.random.default_rng(SEED); b = ((p - x) ** 2).mean(); hit = 0
    for _ in range(n): hit += ((probability(1 + (g.random(len(x))[:, None] > C).sum(1)) - x) ** 2).mean() <= b + 1e-12
    return (1 + int(hit)) / (1 + n)
def limit_hits(k, n): return float(stats.beta.ppf(.95, k + 1, n - k)) if k < n else 1.0
def limit_share(b, n, draws=20000):
    """Largest share w of readings with information, in steps of 0.01, that the mean Brier score b does not exclude at the one-sided level 0.05."""
    g = np.random.default_rng(SEED); u, e, f = g.random((draws, n)), g.integers(1, 9, (draws, n)), g.integers(1, 17, (draws, n)); best = None
    for w in np.arange(0, 1.001, .01):
        if (((2 * np.where(u < w, e, f) - 1) / 32) ** 2).mean(1).__ge__(b - 1e-12).mean() <= .05: break
        best = round(float(w), 2)
    return best                                     # None: even w = 0 is excluded from this side
if __name__ == "__main__":
    r = "rehearsal_" if "--rehearsal" in sys.argv else ""; a = lambda f: json.load(open(f"{HERE}/../{f}")); pk, th = a(f"locked/{r}picked.json"), a(f"locked/{r}throw.json"); day = th["written"][:10]
    cand = {q["id"]: q for q in a("bank/candidates.json")}; got = {x["id"]: x["value"] for x in csv.DictReader(open(f"{HERE}/../results/{r}readings.csv")) if x["value"] not in ("void", "excluded") and not (x["dated"] and x["dated"] <= day)}
    names = [str(i) for i in pk["numbers"]] + [f"Y{i}" for i in pk["yesno"]]; rows = [(q, i, f["band"], got[q]) for i, (q, f) in enumerate(zip(names, th["falls"]), 1) if q in got]; num, yes = [x for x in rows if x[0][0] != "Y"], [x for x in rows if x[0][0] == "Y"]; out = {"final": len([q for q in names if q not in {x["id"] for x in csv.DictReader(open(f"{HERE}/../results/{r}readings.csv"))}]) == 0}
    if num:
        n = len(num); k = sum(b == band_of_value(float(v), cand[int(q)]["cuts"]) for q, _, b, v in num)
        out["first test"] = {"questions": n, "hits": k, "upper_limit_95_hit_probability": round(limit_hits(k, n), 4), "likelihood_ratio_H0_to_hit_probability_1/8": float(f"{np.exp(stats.binom.logpmf(k, n, 1 / 16) - stats.binom.logpmf(k, n, 1 / 8)):.3g}")}
    if yes:
        n = len(yes); p = probability(np.array([b for _, _, b, _ in yes])); x = np.array([float(v) for *_, v in yes]); s = int(((p > .5) == (x == 1)).sum())
        out["second test"] = {"questions": n, "p_brier_permutation": permuted(p, x), "upper_limit_95_share_with_information": limit_share(((p - x) ** 2).mean(), n), "right_side": s, "likelihood_ratio_H0_to_share_1/4": float(f"{np.exp(-s * np.log(1.25) - (n - s) * np.log(.75)):.3g}")}
        if th.get("test_counts"): out["second test"]["p_brier_measured_device_probabilities"] = measured(p, x, [i for _, i, _, _ in yes], th["test_counts"])
    print(json.dumps(out, indent=1))
