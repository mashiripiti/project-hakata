"""The analysis fixed in RULES.md, sections 6 and 7.   python3 score.py [--rehearsal] [--json]      Needs: pip install numpy scipy scoringrules savvi
Every statistic comes from a published package. The ranked probability score (Epstein 1969) is from scoringrules; the tests, the binomial probability and
the Wilson interval are from SciPy; the sequential test is the anytime-valid multinomial test of Lindon and Malek (arXiv 2011.03567) in savvi."""
import csv, json, os, sys
import numpy as np, scoringrules as sr
from scipy import stats
from savvi.multinomial import Multinomial
from bands import HERE, band_of_fall, band_of_value
from read import fall, probability
L = os.path.join(HERE, "../locked/"); ALPHA = 0.01; EACH = ALPHA / 4; YES = ALPHA / 2; SEED = 2027; N = 99999
# the total level of 0.01 is divided in advance: first test 0.005, in equal parts for its two statistics; second test 0.005
def distances(said, came):
    """Ranked probability score of a forecast with all probability on one of sixteen ordered intervals. lean/Hakata.lean proves that it equals the distance between the two intervals."""
    return np.array([sr.rps_score(int(t), np.eye(16)[r - 1]) for r, t in zip(said, came)])
def quarter(r, t):
    """0 for the four intervals nearest to the observed one, 3 for the four farthest; of two equally near, the lower first. Under H0 each has probability 1/4 exactly (proved in Lean)."""
    return sorted(range(1, 17), key=lambda s: (abs(s - t), s)).index(r) // 4
def tail(said, came, rvs, n):
    """One-sided Monte Carlo p-values of the mean score and of the number of hits, given the observations, for configurations drawn by rvs."""
    near = lambda x, axis=-1: np.abs(np.asarray(x) - came).mean(axis=axis); hit = lambda x, axis=-1: (np.asarray(x) == came).sum(axis=axis)
    p = lambda f, side: float(stats.monte_carlo_test(said, rvs, f, alternative=side, n_resamples=n, vectorized=True, batch=5000).pvalue)
    return p(near, "less"), p(hit, "greater")
def summary(said, came, thrown=True, n=N):
    """said: intervals read; came: intervals observed; 1 to 16, in the order of observation."""
    said, came = np.array(said), np.array(came); k = len(came); hits = int((said == came).sum()); b = stats.binomtest(hits, k, 1 / 16, alternative="greater")
    ci = stats.binomtest(hits, k, 1 / 16).proportion_ci(.95, method="wilson"); out = {"questions": k, "mean_score": round(float(distances(said, came).mean()), 3), "hits": hits, "hit_rate_95": [round(float(ci.low), 3), round(float(ci.high), 3)]}
    if not thrown: return out                      # a constant forecast has no sampling distribution under H0: its score is a reference value
    g = np.random.default_rng(SEED); out["p_score"] = tail(said, came, lambda size: g.integers(1, 17, size=size), n)[0]; out["p_hits"] = float(b.pvalue)
    shuffle = lambda f, side: float(stats.permutation_test((said,), f, permutation_type="pairings", alternative=side, n_resamples=n // 10, vectorized=True, rng=np.random.default_rng(SEED)).pvalue)
    if k > 1: out["p_score_permutation"] = shuffle(lambda x, axis=-1: np.abs(x - came).mean(axis=axis), "less"); out["p_hits_permutation"] = shuffle(lambda x, axis=-1: (x == came).sum(axis=axis), "greater")
    look = Multinomial(ALPHA, np.full(4, .25), k=4); p = 1.0
    for r, t in zip(said, came): look.update(np.eye(4, dtype=int)[quarter(r, t)]); p = min(p, 1 / look.odds)
    out["quarters"] = [int(c) for c in look.counts]; out["p_sequential"] = round(float(p), 5)
    return out
def versus(a, b, came, n=N):
    """The quantum arm against the control arm on the same questions: exact McNemar test on hits, paired sign-flip test on scores."""
    a, b, came = map(np.array, (a, b, came)); only, other = int(((a == came) & (b != came)).sum()), int(((b == came) & (a != came)).sum())
    diff = lambda x, y, axis=-1: x.mean(axis=axis) - y.mean(axis=axis)
    return {"hits_quantum_only": only, "hits_control_only": other, "p_hits": float(stats.binomtest(only, only + other, .5, alternative="greater").pvalue) if only + other else 1.0,
            "p_score": float(stats.permutation_test((distances(a, came), distances(b, came)), diff, permutation_type="samples", alternative="less", n_resamples=n // 10, vectorized=True, rng=np.random.default_rng(SEED)).pvalue) if len(came) > 1 else 1.0}
def device(said, came, places, counts, n=N):
    """The primary tests repeated with the sixteen probabilities measured in the 4,000 test shots of the same job in place of 1/16 each."""
    P = np.zeros((2, 16))
    for raw, c in counts.items():
        for odd in (0, 1): P[odd, band_of_fall(*fall(odd, raw)) - 1] += c
    C = (P / P.sum(1, keepdims=True)).cumsum(1)[np.array(places) % 2]; C[:, -1] = 1; g = np.random.default_rng(SEED)
    s, h = tail(np.array(said), np.array(came), lambda size: 1 + (g.random(size)[..., None] > C).sum(-1), n)
    v = [counts.get(f"{i:04b}", 0) for i in range(16)]; return {"p_score": s, "p_hits": h, "p_chi_square_16_vectors": float(stats.chisquare(v).pvalue)}
def bets(p, crowd, x):
    """Paper record: one unit on yes at the price of the crowd if the stated probability is above the estimate of the crowd, one unit on no if it is below. Gain or loss for each question. No money is used."""
    p, crowd, x = map(np.asarray, (p, crowd, x)); return np.where(p > crowd, np.where(x == 1, 1 / crowd - 1, -1.0), np.where(p < crowd, np.where(x == 0, 1 / (1 - crowd) - 1, -1.0), 0.0))
def yesno(said, came, crowd, n=N):
    """The second test. said: intervals read; came: answers 0 or 1; crowd: estimates of the platforms. The probability stated by interval r is (2r - 1)/32. Under H0 the mean Brier score has the
    expectation 341/1024 for every set of answers (proved in Lean). Its distribution, given the answers, is computed by drawing falls."""
    said, x, crowd = np.array(said), np.array(came, float), np.array(crowd, float); p = probability(said); k = len(x); g = np.random.default_rng(SEED); brier = lambda q, axis=-1: ((q - x) ** 2).mean(axis=axis)
    null = np.concatenate([probability(g.integers(1, 17, size=(5000, k))) for _ in range(-(-n // 5000))])[:n]; b = brier(p); drawn = brier(null); gains = bets(null, crowd, x).sum(1)
    return {"questions": k, "mean_brier": round(float(b), 4), "mean_brier_by_chance": round(341 / 1024, 4), "p_brier": float((1 + (drawn <= b + 1e-12).sum()) / (1 + n)), "mean_brier_of_the_crowd": round(float(((crowd - x) ** 2).mean()), 4),
            "right_side": int(((p > .5) == (x == 1)).sum()), "paper_bets": {"gain": round(float(bets(p, crowd, x).sum()), 2), "by_chance_95": [round(float(v), 2) for v in np.quantile(gains, (.025, .975))]}}
def run(picked, bands, readings, candidates, questions, counts=None, n=N):
    """picked: the order, as in locked/picked.json; bands: the interval read at each place; readings: {"12" or "Y12": value, "void" or "excluded"}, in the order in which they were read."""
    names = [str(i) for i in picked["numbers"]] + [f"Y{i}" for i in picked["yesno"]]; said, ctl, place = dict(zip(names, bands)), dict(zip(names, picked["control"])), {q: i for i, q in enumerate(names, 1)}
    use = [q for q, v in readings.items() if q in said and v not in ("void", "excluded")]; num, yes = [q for q in use if q[0] != "Y"], [q for q in use if q[0] == "Y"]; out = {"level": ALPHA}; void = lambda y: sum(v == "void" for q, v in readings.items() if q in said and (q[0] == "Y") == y)
    if num:
        came = {q: band_of_value(float(readings[q]), candidates[int(q)]["cuts"]) for q in num}; S = lambda keep, arm=said, **k: summary([arm[q] for q in keep], [came[q] for q in keep], n=n, **k) if keep else None; first = S(num)
        out["first test"] = {**first, "level_of_each_statistic": EACH, "p_below_line": bool(first["p_score"] <= EACH or first["p_hits"] <= EACH)}; office = lambda o: [q for q in num if candidates[int(q)]["series"].startswith(o)]
        out["first test, secondary"] = {"control arm": S(num, ctl), "quantum against control": versus([said[q] for q in num], [ctl[q] for q in num], [came[q] for q in num], n), "constant forecast, interval 8": S(num, dict.fromkeys(num, 8), thrown=False),
                                        "Federal Reserve Bank of St. Louis": S(office("FRED")), "European Central Bank": S(office("ECB"))}
        out["first test, sensitivity"] = {"voids counted as misses": {"voids": void(False), "p_hits": float(stats.binomtest(first["hits"], len(num) + void(False), 1 / 16, alternative="greater").pvalue)}}
        if counts: out["first test, sensitivity"]["measured device probabilities"] = device([said[q] for q in num], [came[q] for q in num], [place[q] for q in num], counts, n)
    if yes:
        ask = lambda keep, arm=said: yesno([arm[q] for q in keep], [float(readings[q]) for q in keep], [questions[int(q[1:]) - 1]["estimate"] for q in keep], n) if keep else None; second = ask(yes)
        out["second test"] = {**second, "voids": void(True), "level": YES, "p_below_line": bool(second["p_brier"] <= YES)}
        out["second test, secondary"] = {"questions with a number": ask([q for q in yes if questions[int(q[1:]) - 1]["number"]]), "control arm": ask(yes, ctl)}
    return out
if __name__ == "__main__":
    r = "--rehearsal" in sys.argv; a = lambda f: json.load(open(L + ("rehearsal_" if r else "") + f)); bank = lambda f: json.load(open(HERE + "/../bank/" + f))
    if not r and not os.path.exists(L + "throw.json"): sys.exit(print("The execution has not taken place."))
    cand = {q["id"]: q for q in bank("candidates.json")}; yes = bank("binary.json"); pk, th = a("picked.json"), a("throw.json"); f = HERE + ("/../results/rehearsal_readings.csv" if r else "/../results/readings.csv")
    rows = list(csv.DictReader(open(f))) if os.path.exists(f) else []; day = th["written"][:10]
    rd = {x["id"]: "excluded" if x["dated"] and x["dated"] <= day else x["value"] for x in rows}          # a value or an answer dated on or before the day of the execution is excluded
    names = [str(i) for i in pk["numbers"]] + [f"Y{i}" for i in pk["yesno"]]; left = sum(q not in rd for q in names)
    out = {"rehearsal": r, "unread": left, "final": left == 0, "scores": run(pk, [x["band"] for x in th["falls"]], rd, cand, yes, th.get("test_counts"))}
    if "--json" in sys.argv: json.dump(out, open(HERE + "/../results/score.json", "w"), indent=1)
    if left and not r: print(left, "questions without an observation: interim table, not the result")
    print(json.dumps(out["scores"], indent=1))
