"""Candidates of the study, taken from the public question sets of ForecastBench.

Source: https://github.com/forecastingresearch/forecastbench-datasets, Forecasting Research Institute, licence CC BY-SA 4.0, at the commit COMMIT.
Karger E and others (2025), ForecastBench: A Dynamic Benchmark of AI Forecasting Capabilities, ICLR 2025, https://arxiv.org/abs/2409.19839.

Every question of every question set for language models is read. A question on a data series asks for its value on stated dates; each pair of a series and a date
in the sets is one candidate. Questions of prediction platforms have the answer yes or no; the latest version of each is one candidate.
The rules below decide without exception which candidates remain. No candidate is added, removed or changed by hand.
  python3 bank.py DIRECTORY      DIRECTORY is a clone of the source at COMMIT; writes bank/series.json, bank/pairs.csv, bank/binary.json and bank/left_out.csv"""
import csv, glob, json, os, re, subprocess, sys
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "../bank/")
COMMIT = "2d5101b6e057b6ed9184043074c49484071db9ef"
FROM, TO = "2027-01-15", "2027-12-31"                       # first and last date of a value
CLOSE = "2028-03-31"                                        # latest closing date of a question with the answer yes or no
NUMBER, BINARY = ("fred", "dbnomics"), ("polymarket", "metaculus", "manifold", "infer")
OTHER = {"kalshi": "not accessible to the authors' tools", "acled": "the values require an account", "serpapi": "the values require an account", "yfinance": "no documented public access to the values", "wikipedia": "the answers are entries and not values of a series"}
WEATHER = re.compile(r"\b(temperatures?|hottest|coldest|warmest|climate|climate-driven|weather|hurricane|typhoons?|rainfall|snow(fall)?|drought|el ni[nñ]o|la ni[nñ]a|sea ice|global warming|co[2₂]|carbon|methane|emissions?)\b", re.I)
ACCUSED = re.compile(r"\b(indicted|charged|guilty|convicted|arrested|prison|jail|sentenced|agent|sue[ds]?|lawsuit|litigation|punished|dies?|died|deaths?|assassinat\w*|killed)\b", re.I)
ENDED = re.compile(r"\b(before|by)( the)?( (start|beginning) of)?( 1 January| January 1,?)? 2027\b|\b(in|during|by|before|EOY|end of) 2026\b(?![-–])|\bQ4\b|\bthis year\b", re.I)      # the text names a period that ended on or before 1 January 2027
DATE = re.compile(r"\b(19|20)\d\d([-–]\d\d)?\b|\b(January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}\b")

def sets(folder):
    for f in sorted(glob.glob(os.path.join(folder, "datasets/question_sets/20*-llm.json"))): yield json.load(open(f))

def fred(q):
    """Official title, release and unit of a series of FRED, as stated in the question set."""
    title, release = re.match(r"The latest value released in (.*) from the release (.*?)\.?$", q["freeze_datetime_value_explanation"], re.S).groups(); b = q["background"]
    return dict(title=title, office=release, unit=re.search(r"the units of the series: (.*?)\.\s+2\. ", b, re.S).group(1), every=re.search(r"update frequency: (.*?)\s*$", b).group(1), link=q["url"])
ECB = {"EXR": ("exchange rates", ""), "YC": ("yield curves", "Percent"), "CISS": ("systemic stress", "Index"), "EST": ("euro short-term rate", "Percent"), "FM": ("key interest rates", "Percent"), "ILM": ("internal liquidity management", "Millions of Euros")}
def dbnomics(q):
    """Title and data set of a series of DBnomics, as stated in the question set, and the unit of the data set."""
    title = re.search("time series “(.*?)” on", q["question"]).group(1) if "“" in q["question"] else q["question"]; provider, data, code = q["id"].split("_", 2); what, unit = ECB.get(data, ("", ""))
    if data == "EXR": unit = f"{code.split('.')[1]} per euro" if code.endswith("SP00.A") else "Index, first quarter of 1999 = 100"
    return dict(title=title, office=f"European Central Bank, {what}" if what else provider, unit=unit, every="Daily", link=q["url"])

def build(folder):
    at = subprocess.run(["git", "-C", folder, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(); assert at == COMMIT, at
    series, pairs, binary, out, seen = {}, {}, {}, [], Counter()
    for d in sets(folder):
        for q in d["questions"]:
            s, i = q["source"], q["id"]
            if not isinstance(i, str): continue                       # a combination of two questions of the same set
            seen[s] += 1
            if s in NUMBER:
                key = "FRED/" + i if s == "fred" else "/".join(i.split("_", 2)); series[key] = (fred if s == "fred" else dbnomics)(q)
                for x in q["resolution_dates"]: pairs.setdefault((key, x), []).append(d["forecast_due_date"])
            elif s in BINARY: binary[s, i] = (d["forecast_due_date"], q)
    for s, n in sorted(seen.items()):
        if s not in NUMBER + BINARY: out.append(["source", s, n, OTHER[s]])
    weather = sorted(k for k in series if k.startswith("meteofrance/"))
    for k in weather: del series[k]; out.append(["series", k, sum(a == k and FROM <= x <= TO for a, x in pairs), "weather and climate"])
    kept = [(k, x, v) for (k, x), v in sorted(pairs.items()) if k in series and FROM <= x <= TO]
    answers = {}
    for f in glob.glob(os.path.join(folder, "datasets/resolution_sets/20*_resolution_set.json")):
        d = json.load(open(f))
        for r in d["resolutions"]:
            if r["source"] in BINARY and isinstance(r["id"], str): answers[r["source"], r["id"], d["forecast_due_date"]] = r
    yes = []
    for (s, i), (due, q) in sorted(binary.items()):
        close = q["market_info_close_datetime"][:10]; r = answers.get((s, i, due)); text = " ".join(q["question"].split())
        if not FROM <= close <= CLOSE: continue
        why = ("no entry in the answer file of its set" if r is None else "answer already known" if r["resolved"] else "a period that ended on or before 1 January 2027" if ENDED.search(text) else "weather and climate" if WEATHER.search(text)
               else "an accusation against, or the death of, a person or a company" if ACCUSED.search(text) else "estimate of the platform at most 0.01 or at least 0.99" if not .01 < r["resolved_to"] < .99 else None)
        if why: out.append(["question", f"{s}/{i}", 1, why, text]); continue
        rule = q["market_info_resolution_criteria"].strip()
        yes.append(dict(key=f"{s}/{i}", question=text, closes=close, set=due, link=q["url"], estimate=round(r["resolved_to"], 4), estimate_of=r["resolution_date"], number=bool(re.search(r"\d", DATE.sub("", text))), rule="" if rule == "N/A" else rule))
    return series, kept, yes, out

def write(folder):
    series, kept, yes, out = build(folder); os.makedirs(OUT, exist_ok=True); table = lambda f: csv.writer(f, lineterminator="\n")
    json.dump(series, open(OUT + "series.json", "w"), ensure_ascii=False, indent=0, sort_keys=True); json.dump(yes, open(OUT + "binary.json", "w"), ensure_ascii=False, indent=0)
    with open(OUT + "pairs.csv", "w") as f: w = table(f); w.writerow(["series", "date", "sets"]); w.writerows([k, x, " ".join(v)] for k, x, v in kept)
    with open(OUT + "left_out.csv", "w") as f: w = table(f); w.writerow(["kind", "key", "number", "reason", "text"]); w.writerows(r + [""] * (5 - len(r)) for r in out)
    print(len(series), "series,", len(kept), "pairs of a series and a date,", len(yes), "questions with the answer yes or no"); print(dict(Counter((r[0], r[3]) for r in out)))

if __name__ == "__main__": write(sys.argv[1])
