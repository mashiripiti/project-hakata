"""Secondary analysis 7.7 (g) of RULES.md. It has no part in the decision on H0.   python3 shona.py [--rehearsal | --selftest]      Needs: numpy
The questions with the answer yes or no, read with the meanings that diviners in Zimbabwe gave for the question "will the hunter kill?": three of the Chibi District by majority
(Hunt, N. A., NADA 27, 1950, pp. 42-43), one Korekore and one Zezuru (Hunt, NADA 31, 1954, pp. 18-21). pool/hunt.csv has the three tables. A fall that they read as a kill says yes, one without a kill
says no; "throw again" and the one unclear reading say nothing. The statistic is the number of readings that say what came. Its distribution under H0, given the answers, is exact: a sum of two binomial numbers."""
import csv, json, sys
import numpy as np
from math import comb
from bands import HERE
TABLES = {k: {int(r["range"]): {"yes": 1, "no": 0}.get(r["hunt_" + k]) for r in csv.DictReader(open(HERE + "/../pool/hunt.csv"))} for k in ("chibi_1950", "korekore_1954", "zezuru_1954")}
def binomial(n, p): return np.array([comb(n, k) * p ** k * (1 - p) ** (n - k) for k in range(n + 1)])
def test(table, bands, came):
    """bands: intervals 1 to 16; came: answers 0 or 1. The one-sided probability of at least as many right readings by chance."""
    said = [table[b] for b in bands]; right = sum(s == c for s, c in zip(said, came)); ones = sum(came); v = list(table.values())
    chance = np.convolve(binomial(ones, v.count(1) / 16), binomial(len(came) - ones, v.count(0) / 16))
    return {"readings": sum(s is not None for s in said), "right": right, "right_by_chance": round(float(chance @ np.arange(len(chance))), 2), "p": float(min(1, chance[right:].sum()))}
if __name__ == "__main__":
    if "--selftest" in sys.argv:
        g = np.random.default_rng(1); came = [int(x) for x in g.random(257) < .4]; T = 20000
        for k, t in TABLES.items():
            assert set(t) == set(range(1, 17)); perfect = [next(r for r in t if t[r] == c) for c in came]; assert test(t, perfect, came)["right"] == 257 and test(t, perfect, came)["p"] < 1e-9
            v = np.array([-1 if t[r] is None else t[r] for r in range(1, 17)]); n = (v[g.integers(0, 16, (T, 257))] == np.array(came)).sum(1); line = next(x for x in range(258) if np.mean(n >= x) <= .05); lowest = [b for b in range(1, 17)]
            one = test(t, [int(x) for x in g.integers(1, 17, 257)], came); chance = np.convolve(binomial(sum(came), sum(v == 1) / 16), binomial(257 - sum(came), sum(v == 0) / 16)); assert abs(chance[line:].sum() - np.mean(n >= line)) < .006 and abs(chance.sum() - 1) < 1e-9; print(k, "yes", sum(v == 1), "no", sum(v == 0), "nothing", sum(v == -1), "| one random throw:", one)
        sys.exit(print("shona PASS"))
    r = "rehearsal_" if "--rehearsal" in sys.argv else ""; a = lambda f: json.load(open(f"{HERE}/../{f}")); pk, th = a(f"locked/{r}picked.json"), a(f"locked/{r}throw.json"); day = th["written"][:10]
    got = {x["id"]: float(x["value"]) for x in csv.DictReader(open(f"{HERE}/../results/{r}readings.csv")) if x["id"][0] == "Y" and x["value"] in ("0", "1") and not (x["dated"] and x["dated"] <= day)}
    rows = [(f["band"], int(got[f"Y{i}"])) for i, f in zip(pk["yesno"], th["falls"][len(pk["numbers"]):]) if f"Y{i}" in got]; arm = pk["control"][len(pk["numbers"]):]; other = [(b, int(got[f"Y{i}"])) for i, b in zip(pk["yesno"], arm) if f"Y{i}" in got]
    print(json.dumps({"questions": len(rows), **{k: {"quantum arm": test(t, *zip(*rows)), "control arm": test(t, *zip(*other))} for k, t in TABLES.items()}} if rows else {"questions": 0}, indent=1))
