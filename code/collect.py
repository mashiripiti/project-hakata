"""Observation of the true values, every day. This program does not open the outcomes of the execution.
  python3 collect.py              reads the values that are due
  python3 collect.py --check      tests whether each source answers and can be read; stores no value of the study
  python3 collect.py --selftest   without the network

Numbers. The observation is the value dated on the date of the question or, without one, the last value dated before it. It is read as soon as the series has a value of that date or of a later one,
and at the latest GRACE days after the date. If by then the last value is older than OLD days before the date, the series has ended and the question is void.
The first source is the one from which the cuts were computed. From SECOND days after the date the second source, DBnomics, is asked if the first gives no value; it exists for the series of the European Central Bank only.
Questions with the answer yes or no. The observation is the answer that ForecastBench records for the question in the answer file of its set. An answer other than 0 or 1 makes the question void.
A question without an observation SHEET days after its date, or on FINAL if that is earlier, is listed in results/reading_sheet.csv for two readers."""
import csv, datetime as D, gzip, hashlib, json, os, subprocess, sys, time
import cuts
from bands import HERE
ROOT = os.path.join(HERE, ".."); OUT = os.path.join(ROOT, "results/"); HEAD = ["id", "value", "dated", "read_on", "address", "sha256", "reader"]
GRACE, OLD, SECOND, SHEET, FINAL = 90, 31, 14, 100, "2028-04-15"; KEEP = 2_000_000       # of answers above two million bytes, and of all answers of FRED, only the SHA-256 value is stored
ANSWERS = "https://raw.githubusercontent.com/forecastingresearch/forecastbench-datasets/main/datasets/resolution_sets/{}_resolution_set.json"
day = lambda s: D.date.fromisoformat(s).toordinal()
load = lambda f: json.load(open(os.path.join(ROOT, f)))
def observation(past, date, today):
    """past: [(date, text)] in order. Returns (text, its date), None if it is too early, or "void"."""
    before = [p for p in past if p[0] <= date]; later = any(a >= date for a, _ in past)
    if not later and day(today) < day(date) + GRACE: return None
    if not before or not later and day(date) - day(before[-1][0]) > OLD: return "void" if day(today) >= day(date) + GRACE else None
    return before[-1][1], before[-1][0]
def recent(address, date):
    """The same address, from 400 days before the date."""
    return address.replace(cuts.START, (D.date.fromisoformat(date) - D.timedelta(400)).isoformat())
def read(q, who, get, kept):
    """The values of the series of a question: [(date, text)], the answer as received and the address."""
    u = recent(q["address"], q["date"]) if who == "first source" else q["second"]
    if u not in kept: kept[u] = get(u)
    code, body = kept[u]
    if code != 200: raise OSError(f"answer {code}")
    if who == "first source": return cuts.values(q["series"], body), body, u
    s = json.loads(body)["series"]["docs"][0]; return sorted((a, repr(v)) for a, v in zip(s["period"], s["value"]) if isinstance(v, (int, float))), body, u
def store(i, b, keep=True):
    """The SHA-256 value of an answer. The answer itself is stored too, except answers of FRED, whose terms do not allow copies, and answers above KEEP bytes."""
    if keep and len(b) <= KEEP: os.makedirs(OUT + "raw", exist_ok=True); open(f"{OUT}raw/{i}.gz", "wb").write(gzip.compress(b, mtime=0))
    return hashlib.sha256(b).hexdigest()
def receive(u): time.sleep(cuts.PAUSE); return cuts.receive(u)
def main(today, get=receive):
    if not os.path.exists(ROOT + "/locked/picked.json"): return print("The order has not been computed.")
    p = load("locked/picked.json"); by = {q["id"]: q for q in load("bank/candidates.json")}; yes = load("bank/binary.json"); f = OUT + "readings.csv"
    done = {r["id"] for r in csv.DictReader(open(f))} if os.path.exists(f) else set(); new, sheet, kept = [], [], {}; os.makedirs(OUT, exist_ok=True)
    for i in p["numbers"]:
        q = by[i]; late = day(today) - day(q["date"])
        if str(i) in done or late < 0: continue
        for who in ["first source"] + (["second source"] if q["second"] and late >= SECOND else []):
            try: past, body, u = read(q, who, get, kept)
            except Exception as e: print("not available:", i, q["series"], who, type(e).__name__, *str(e).split(), late, "days late"); continue
            got = observation(past, q["date"], today)
            if got is None: continue
            new.append([i, *(("void", "") if got == "void" else got), today, u, store(i, body, not q["series"].startswith("FRED/")), who]); print("read", *new[-1][:3], who); break
        else:
            if late >= SHEET: sheet.append([i, q["question"], q["unit"], q["date"], q["page"]])
    for i in p["yesno"]:
        q = yes[i - 1]; n = f"Y{i}"
        if n in done: continue
        u = ANSWERS.format(q["set"]); source, key = q["key"].split("/", 1)
        try:
            if u not in kept: kept[u] = get(u); kept[u] += ({(r["source"], str(r["id"])): r for r in json.loads(kept[u][1])["resolutions"]},) if kept[u][0] == 200 else ({},)
            r = kept[u][2].get((source, key))
        except Exception as e: print("not available:", n, type(e).__name__, *str(e).split(), day(today) - day(q["closes"]), "days late"); continue
        if r and r["resolved"]: v = {0: "0", 1: "1"}.get(r["resolved_to"], "void"); new.append([n, v, r["resolution_date"], today, u, store(q["set"], kept[u][1]), "first source"]); print("read", n, v)
        elif day(today) - day(q["closes"]) >= SHEET or today >= FINAL: sheet.append([n, q["question"], "yes or no", q["closes"], q["link"]])
    if new:
        first = not os.path.exists(f)
        with open(f, "a", newline="") as h: w = csv.writer(h, lineterminator="\n"); [w.writerow(HEAD)] if first else None; w.writerows(new)
    if sheet:
        with open(OUT + "reading_sheet.csv", "w", newline="") as h: w = csv.writer(h, lineterminator="\n"); w.writerow(["id", "question", "unit", "date", "source"]); w.writerows(sheet)
    print(len(new), "observations read,", len(sheet), "for two readers"); return new, sheet
def check(get=receive):
    """One series of each release of each office at both sources, and the answer files of all sets in use."""
    rows, seen = [], set(); today = D.datetime.now(D.timezone.utc).date().isoformat()
    for q in load("bank/candidates.json"):
        if (q["office"]) in seen: continue
        seen.add(q["office"])
        for who in ["first source"] + (["second source"] if q["second"] else []):       # the first source at the date of the cuts; the second at the last date that it has, compared with the first
            try: past, _, u = read({**q, "date": q["last"]}, who, get, {}); d, want = (q["last"], q["last_value"]) if who == "first source" else (past[-1][0], dict(given)[past[-1][0]]); given = past if who == "first source" else given; v = dict(past)[d]; ok = abs(float(v) - float(want)) <= 1e-6 * abs(float(want))
            except Exception as e: v, d, want, ok = f"{type(e).__name__}: {e}"[:120], "", "", False
            rows.append([q["series"], who, "agrees" if ok else "DIFFERS", v, d, want]); print(*rows[-1], flush=True)
    for s in sorted({q["set"] for q in load("bank/binary.json")}):
        try: code, body = get(ANSWERS.format(s)); have = {(r["source"], str(r["id"])) for r in json.loads(body)["resolutions"]}; miss = [q["key"] for q in load("bank/binary.json") if q["set"] == s and tuple(q["key"].split("/", 1)) not in have]
        except Exception as e: miss = [str(e)]
        rows.append([s, "answer file", "DIFFERS" if miss else "agrees", "", "", ""]); print(*rows[-1][:3], flush=True)
    with open(OUT + "sources.csv", "w", newline="") as h: w = csv.writer(h, lineterminator="\n"); w.writerow(["series", "source", "state", "value", "date", "compared_with"]); w.writerows(rows)
    return sum(r[2] == "DIFFERS" for r in rows)
def selftest():
    import shutil, tempfile
    global ROOT, OUT
    o = observation; p = [("2027-03-01", "1.5"), ("2027-03-04", "1.6")]
    assert o(p, "2027-03-04", "2027-03-05") == ("1.6", "2027-03-04") and o(p, "2027-03-03", "2027-03-05") == ("1.5", "2027-03-01") and o(p, "2027-03-06", "2027-03-07") is None
    assert o(p, "2027-03-06", "2027-06-04") == ("1.6", "2027-03-04") and o(p, "2027-05-01", "2027-07-30") == "void" and o(p, "2027-05-01", "2027-07-29") is None and o([], "2027-05-01", "2027-07-30") == "void"
    cand, yes = load("bank/candidates.json"), load("bank/binary.json"); real, out = ROOT, OUT; ROOT = tempfile.mkdtemp(); OUT = ROOT + "/results/"
    for d in ("bank", "locked"): os.makedirs(f"{ROOT}/{d}")
    for f in ("candidates.json", "binary.json"): shutil.copy(f"{real}/bank/{f}", f"{ROOT}/bank/")
    json.dump({"numbers": [q["id"] for q in cand], "yesno": list(range(1, len(yes) + 1))}, open(ROOT + "/locked/picked.json", "w")); dates = [(D.date(2026, 1, 1) + D.timedelta(i)).isoformat() for i in range(0, 830, 7)]
    def world(end, silent=()):
        """Constructed answers in the form of each source, with a value every seventh day up to a date."""
        have = [d for d in dates if d <= end]
        def get(u):
            if any(s in u for s in silent): return 503, b""
            if "fredgraph" in u: return 200, ("observation_date,X\n" + "".join(f"{d},{i}.5\n" for i, d in enumerate(have))).encode()
            if "data-api.ecb" in u: return 200, ("KEY,TIME_PERIOD,OBS_VALUE\n" + "".join(f"K,{d},{i}.5\n" for i, d in enumerate(have))).encode()
            if "nomics" in u: return 200, json.dumps({"series": {"docs": [{"period": have, "value": [i + .5 for i in range(len(have))]}]}}).encode()
            s = u.split("/")[-1][:10]; return 200, json.dumps({"resolutions": [dict(source=q["key"].split("/", 1)[0], id=q["key"].split("/", 1)[1], resolved=q["closes"] <= end, resolved_to=1.0 if k % 3 else .4 if k % 2 else 0.0, resolution_date=q["closes"]) for k, q in enumerate(yes) if q["set"] == s]}).encode()
        return get
    assert main("2027-01-14", world("2027-01-14"))[0] == []
    n, _ = main("2027-07-01", world("2027-06-30")); want = {str(q["id"]) for q in cand if q["date"] <= dates[[d <= "2027-06-30" for d in dates].index(False) - 1]} | {f"Y{i}" for i, q in enumerate(yes, 1) if q["closes"] <= "2027-06-30"}
    assert {str(r[0]) for r in n} == want and {r[6] for r in n} == {"first source"}; by = {q["id"]: q for q in cand}
    assert all(r[2] == max(d for d in dates if d <= by[r[0]]["date"]) and r[1] == f"{dates.index(r[2])}.5" for r in n if isinstance(r[0], int)); assert main("2027-07-01", world("2027-06-30"))[0] == []      # each value is read once
    m, _ = main("2028-02-10", world("2028-02-09", ("data-api.ecb",))); assert {r[6] for r in m} == {"first source", "second source"} and all(by[r[0]]["second"] for r in m if r[6] == "second source") and not {r[0] for r in n} & {r[0] for r in m}
    k, s = main("2028-05-01", world("2028-04-30", ("http",))); assert k == [] and {r[0] for r in s} == {f"Y{i}" for i, q in enumerate(yes, 1) if q["closes"] > "2028-02-09"}
    k, s = main("2028-05-01", world("2028-04-09")); assert not s and len(n) + len(m) + len(k) == len(cand) + len(yes); ROOT, OUT = real, out
    print("collect PASS:", len(cand), "candidates and", len(yes), "questions with the answer yes or no are read from constructed answers")
if __name__ == "__main__":
    if "--selftest" in sys.argv: selftest()
    elif "--check" in sys.argv: sys.exit(1 if check() else 0)
    else: main(D.datetime.now(D.timezone.utc).date().isoformat())
