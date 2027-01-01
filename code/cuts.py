"""Cuts of the candidates. For each series that bank.py keeps, the past values are read from the office that publishes them, and the fifteen cuts of each date are computed by one formula.

  L  last published value, of the date t0;   h  number of days from t0 to the date of the question;
  s  root mean square of all changes of the series over h days within the five years before t0;   z(i)  quantile i/16 of the standard normal distribution.
  cut(i) = L + s z(i),  i = 1 ... 15
Under the assumption that the change over h days has the normal distribution with mean 0 and standard deviation s, each of the sixteen intervals has the probability 1/16. The test does
not depend on this assumption (RULES.md, section 7). For series in per cent and for series with a value of zero or less the changes are differences; for all others they are differences of logarithms.
The value on a day is the last value dated on or before that day.

Decimals. The cuts are rounded to the number of decimals that the source prints, or to fewer if a smaller number already gives steps of at most s/20. The rounded cuts must be strictly
increasing. Each interval therefore contains at least one number with the printed decimals. A date for which this is not the case is excluded.

A series is excluded if one of these conditions is not met:
  its last value is dated on or after LATEST;   its values cover at least DAYS days before t0;   at least CHANGES changes over h days exist;
  it has at least DISTINCT different values in the last two years;   no single value makes up more than half of the values of the last two years.

Output: bank/cuts.json, with the address, the time of reading, the number of past values and the SHA-256 value of each answer as received. The past values themselves are not stored.
  python3 cuts.py                 reads all series, one source after the other, with a pause between two requests; stops if a source refuses
  python3 cuts.py --selftest      without the network"""
import bisect, csv, datetime as D, hashlib, io, json, math, os, subprocess, sys, time
from statistics import NormalDist
HERE = os.path.dirname(os.path.abspath(__file__)); BANK = os.path.join(HERE, "../bank/")
Z = [NormalDist().inv_cdf(i / 16) for i in range(1, 16)]; YEARS = 5
START, LATEST, DAYS, CHANGES, DISTINCT, PAUSE = "2014-01-01", "2026-12-01", 900, 30, 20, 2

def address(key):
    office, rest = key.split("/", 1)
    return f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={rest}&cosd={START}" if office == "FRED" else f"https://data-api.ecb.europa.eu/service/data/{rest}?format=csvdata&startPeriod={START}"

def receive(url):
    r = subprocess.run(["curl", "-sS", "-L", "--max-time", "90", "-w", "\n%{http_code}", url], capture_output=True); body, _, code = r.stdout.rpartition(b"\n"); return int(code or 0), body

def values(key, body):
    """The dated values of an answer, as [date, text of the value]."""
    rows = list(csv.DictReader(io.StringIO(body.decode("utf-8-sig"))))
    if key.startswith("FRED/"): d, v = list(rows[0])[:2]; out = [(r[d], r[v]) for r in rows]
    else: out = [(r["TIME_PERIOD"], r["OBS_VALUE"]) for r in rows]
    return sorted((a, b.strip()) for a, b in out if len(a) == 10 and b.strip() not in ("", ".", "NaN"))

day = lambda s: D.date.fromisoformat(s).toordinal()
def decimals(texts): return max(len(t.partition(".")[2]) if "e" not in t.lower() else 0 for t in texts)

def cuts(past, unit, dates):
    """past: [(date, text)]. Returns the description of the series and {date: cuts or the reason of an exclusion}."""
    t = [day(a) for a, _ in past]; x = [float(b) for _, b in past]; last, t0 = x[-1], t[-1]; two = [b for a, b in zip(t, x) if a > t0 - 730]
    info = dict(values=len(x), first=past[0][0], last=past[-1][0], last_value=past[-1][1])
    why = (f"no value dated on or after {LATEST}" if past[-1][0] < LATEST else f"values cover fewer than {DAYS} days" if t0 - t[0] < DAYS else f"fewer than {DISTINCT} different values in two years" if len(set(two)) < DISTINCT
           else "one value makes up more than half of the values of two years" if max(map(two.count, set(two))) * 2 > len(two) else None)
    if why: return {**info, "excluded": why}
    log = unit != "Percent" and min(x) > 0; f = math.log if log else float; y = [f(v) for v in x]; given = decimals([b for _, b in past[-250:]]); at = lambda u: y[bisect.bisect_right(t, u) - 1]; out = {}
    for q in dates:
        h = day(q) - t0; ch = [at(u + h) - y[i] for i, u in enumerate(t) if u >= t0 - 365.25 * YEARS and u + h <= t0]
        if len(ch) < CHANGES: out[q] = dict(excluded=f"fewer than {CHANGES} past changes"); continue
        s = math.sqrt(sum(c * c for c in ch) / len(ch)); raw = [math.exp(y[-1] + s * z) if log else y[-1] + s * z for z in Z]; step = (raw[8] - raw[6]) / (Z[8] - Z[6]) / 20
        d = next((k for k in range(given + 1) if 10 ** -k <= step), given); c = [round(v, d) if d else int(round(v)) for v in raw]
        out[q] = dict(days=h, changes=len(ch), spread=float(f"{s:.6g}"), decimals=d, cuts=c) if all(a < b for a, b in zip(c, c[1:])) else dict(excluded="the rounded cuts are not strictly increasing")
    return {**info, "scale": "logarithm" if log else "difference", "decimals": given, "dates": out}

def run():
    series = json.load(open(BANK + "series.json")); pairs = {}; out = {}
    for r in csv.DictReader(open(BANK + "pairs.csv")): pairs.setdefault(r["series"], []).append(r["date"])
    for n, key in enumerate(sorted(pairs), 1):
        url = address(key); code, body = receive(url)
        if code in (0, 429, 500, 502, 503, 504): time.sleep(30); code, body = receive(url)          # one repetition after a passing failure
        if code in (401, 403, 429): json.dump(out, open(BANK + "cuts_incomplete.json", "w")); raise SystemExit(f"The source refuses the request ({code}): {url}. Stopped after {n - 1} series.")
        head = dict(address=url, read_at=D.datetime.now(D.timezone.utc).isoformat(timespec="seconds"), sha256=hashlib.sha256(body).hexdigest(), bytes=len(body))
        try: past = values(key, body) if code == 200 else []
        except (KeyError, IndexError, UnicodeDecodeError): past = []
        out[key] = {**head, **(cuts(past, series[key]["unit"], sorted(pairs[key])) if past else {"excluded": f"no values at the source ({code})"})}
        print(n, key, out[key].get("values"), out[key].get("last"), out[key].get("excluded", "") or sum("cuts" in v for v in out[key]["dates"].values()), flush=True); time.sleep(PAUSE)
    json.dump(out, open(BANK + "cuts.json", "w"), ensure_ascii=False, indent=0, sort_keys=True)
    print(len(out), "series read,", sum("dates" in v for v in out.values()), "kept;", sum("cuts" in w for v in out.values() for w in v.get("dates", {}).values()), "candidates")

def selftest():
    import random
    g = random.Random(7); d0 = D.date(2018, 1, 1); days = [d0 + D.timedelta(i) for i in range((D.date(2026, 12, 30) - d0).days + 1)]; days = [d for d in days if d.weekday() < 5]
    v, past = 4.0, []
    for d in days: v += g.gauss(0, .05); past.append((d.isoformat(), f"{v:.2f}"))
    r = cuts(past, "Percent", ["2027-02-15", "2027-12-20"]); a, b = r["dates"]["2027-02-15"], r["dates"]["2027-12-20"]
    assert r["scale"] == "difference" and a["decimals"] == 2 and b["cuts"][14] - b["cuts"][0] > a["cuts"][14] - a["cuts"][0] and abs(a["cuts"][7] - float(past[-1][1])) < .006 and a["days"] == 47 and abs(a["spread"] - .05 * math.sqrt(47 * 5 / 7)) < .12, r
    w = 5000.0; idx = []
    for d in days: w *= math.exp(g.gauss(0, .01)); idx.append((d.isoformat(), f"{w:.2f}"))
    r = cuts(idx, "Index", ["2027-06-18"]); c = r["dates"]["2027-06-18"]; assert r["scale"] == "logarithm" and c["decimals"] == 0 and all(isinstance(k, int) for k in c["cuts"]) and c["cuts"][0] * c["cuts"][14] / c["cuts"][7] ** 2 - 1 < .01
    assert "different values" in cuts([(a, "4.25") for a, _ in past], "Percent", ["2027-02-15"])["excluded"]; assert "cover fewer" in cuts(past[-300:], "Percent", ["2027-02-15"])["excluded"]; assert "dated on" in cuts(past[:-60], "Percent", ["2027-02-15"])["excluded"]
    mostly = [(a, "0.00" if i % 3 else f"{i % 97 / 10:.2f}") for i, (a, _) in enumerate(past)]; assert "more than half" in cuts(mostly, "Percent", ["2027-02-15"])["excluded"]
    small = [(a, f"{4 + (i % 25) / 100:.1f}") for i, (a, _) in enumerate(past)]; assert "different" in cuts(small, "Percent", ["2027-02-15"])["excluded"]
    assert values("FRED/X", b"observation_date,X\n2026-12-29,4.1\n2026-12-30,.\n2026-12-31,\n") == [("2026-12-29", "4.1")]
    assert values("ECB/YC/K", b"KEY,FREQ,TIME_PERIOD,OBS_VALUE,OBS_STATUS\nYC.K,B,2026-12-30,3.7163897717,A\nYC.K,B,2026-12-29,3.7,A\n") == [("2026-12-29", "3.7"), ("2026-12-30", "3.7163897717")]
    print("cuts PASS")

if __name__ == "__main__": selftest() if "--selftest" in sys.argv else run()
