"""Test of the complete analysis on simulated data, without the files of the study. Requirements as for score.py."""
import collections, datetime as D, itertools, json, os, random
import numpy as np
from bands import HERE, band_of_fall, band_of_value; import pick, throw, score, read
P, Q = read.CANDIDATES, read.YESNO; by = {q["id"]: q for q in P}; TOTAL = pick.NUMBER + len(Q)
OLD = "6DDD8AE9C33C2E7BBE5638ABE4406AE7B34759298A34804D54EB70484B244B056C553636EF4F23A735BB9B318D709B2D88A9FE90A15CB5333ACB796ECBFCBE32"  # NIST pulse of 31 Dec 2026, 13:30 UTC
assert sorted(band_of_fall(*f) for f in itertools.product((0, 1), repeat=4)) == list(range(1, 17)); assert band_of_fall(1, 1, 1, 1) == 16 and band_of_fall(0, 0, 0, 0) == 1
for q in P:                                   # each cut of each candidate lies in the interval stated by the rule
    c = q["cuts"]; assert len(c) == 15 and all(a < b for a, b in zip(c, c[1:])) and [band_of_value(x, c) for x in c] == list(range(1, 16)) and band_of_value(c[-1] + 1e-6 * max(1, abs(c[-1])), c) == 16
numbers = pick.pick(OLD, P); assert len(numbers) == len(set(numbers)) == 300 and numbers == pick.pick(OLD, P[::-1]); held = collections.defaultdict(list)
for i in numbers: held[by[i]["series"]].append(D.date.fromisoformat(by[i]["date"]))
assert all(len(v) <= 2 and (len(v) == 1 or abs((v[0] - v[1]).days) >= 92) for v in held.values()); print("questions on numbers:", len(numbers), "on", len(held), "series; months", dict(sorted(collections.Counter(by[i]["date"][:7] for i in numbers).items())))
yes = pick.order(OLD, range(1, len(Q) + 1), "Y"); assert sorted(yes) == list(range(1, len(Q) + 1)); picked = {"numbers": numbers, "yesno": yes, "control": pick.control(OLD, TOTAL)}
even = collections.Counter(b for s in range(300) for b in pick.control(str(s), TOTAL)); m = 300 * TOTAL / 16; assert set(even) == set(range(1, 17)) and max(even.values()) < 1.05 * m and min(even.values()) > .95 * m
raw, _, meta = throw.pretend(20261231); fl = throw.falls(raw); assert len(fl) == TOTAL and fl[0]["open"] == [int(b) for b in raw[0]] and fl[1]["open"] == [1 - int(b) for b in raw[1]]
lazy = collections.Counter(f["band"] for f in throw.falls(["1111"] * 300)); assert lazy == {16: 150, 1: 150}
L = HERE + "/../locked/"; os.makedirs(HERE + "/../results", exist_ok=True)
json.dump({"source": "REHEARSAL: NIST pulse of 31 December 2026, 13:30 UTC", "value": OLD, **picked}, open(L + "rehearsal_picked.json", "w")); json.dump({**meta, "written": "2027-01-01T00:00:00+00:00", "falls": fl}, open(L + "rehearsal_throw.json", "w"), separators=(",", ":")); g = random.Random(7)
def value(q, b): c = q["cuts"]; return c[0] - 1 if b == 1 else c[14] + 1 if b == 16 else c[b - 1]
def world(target=None, answer=None):          # a simulated 2027: a value inside a given interval, or uniform; an answer as given, or with the probability that the crowd states
    return {**{str(i): value(by[i], target(k) if target else g.randint(1, 16)) for k, i in enumerate(numbers)}, **{f"Y{i}": answer(k) if answer else int(g.random() < Q[i - 1]["estimate"]) for k, i in enumerate(yes)}}
bands = [f["band"] for f in fl]; R = lambda rd, n=999, b=bands: score.run(picked, b, rd, by, Q, None, n)
t = R(world(lambda k: bands[k], lambda k: int(bands[300 + k] > 8))); a, b = t["first test"], t["second test"]; assert a["hits"] == 300 and a["mean_score"] == 0 and a["p_sequential"] < 1e-9 and a["p_below_line"] and b["right_side"] == len(Q) and b["p_below_line"]
assert all(score.distances([r], [t])[0] == abs(r - t) for r in range(1, 17) for t in range(1, 17)); assert all(collections.Counter(score.quarter(r, t) for r in range(1, 17)) == {0: 4, 1: 4, 2: 4, 3: 4} for t in range(1, 17))
assert all(abs(np.mean([(read.probability(r) - x) ** 2 for r in range(1, 17)]) - 341 / 1024) < 1e-12 for x in (0, 1)); assert list(score.bets([.9, .9, .1, .1, .5], [.25, .25, .25, .25, .5], [1, 0, 0, 1, 1])) == [3, -1, 1 / .75 - 1, -1, 0]
one = R(world(), 9999); print("a simulated year under H0:", one["first test"], one["second test"])
alarms = np.zeros(4); T = 400                 # simulated years under H0
for s in range(T):
    f = random.Random(s * 1000); w = world(); h = score.summary([f.randint(1, 16) for _ in range(300)], [band_of_value(w[str(i)], by[i]["cuts"]) for i in numbers], n=199); k = score.yesno([f.randint(1, 16) for _ in yes], [w[f"Y{i}"] for i in yes], [Q[i - 1]["estimate"] for i in yes], 199)
    alarms += [h["p_score"] <= .05, h["p_hits"] <= .05, h["p_sequential"] <= .05, k["p_brier"] <= .05]
print("rejections in %d simulated years under H0 at the 0.05 level: score %d, hits %d, sequential test after every reading %d, Brier score %d" % (T, *alarms)); assert max(alarms[0], alarms[1], alarms[3]) < 36 and alarms[2] <= 30
rd = world(); rd[str(numbers[3])] = "void"; rd[str(numbers[4])] = "excluded"; rd[f"Y{yes[0]}"] = "void"; x = R(rd); assert x["first test"]["questions"] == 298 and x["first test, sensitivity"]["voids counted as misses"]["voids"] == 1 and x["second test"]["questions"] == len(Q) - 1 and x["second test"]["voids"] == 1
even = {f"{i:04b}": 250 for i in range(16)}; w = world(); d = score.device(bands[:300], [band_of_value(w[str(i)], by[i]["cuts"]) for i in numbers], range(1, 301), even, 999); assert d["p_chi_square_16_vectors"] == 1
stuck = score.device([16 if k % 2 == 0 else 1 for k in range(300)], [16 if k % 2 == 0 else 1 for k in range(300)], range(1, 301), {"1111": 4000}, 199); assert stuck["p_hits"] == 1 and stuck["p_score"] == 1      # a constant forecast has no sampling distribution
assert score.versus(bands[:300], picked["control"][:300], bands[:300], 999)["p_hits"] < 1e-9
with open(HERE + "/../results/rehearsal_readings.csv", "w") as f: f.write("id,value,dated,read_on,address,sha256,reader\n" + "".join(f"{i},{v},,rehearsal,simulated,,\n" for i, v in rd.items()))
for k in (0, 1, 299): print(read.number(by[numbers[k]], k + 1, raw[k]))
print(read.yesno(yes[0], 301, raw[300])); print("ALL PASS")
