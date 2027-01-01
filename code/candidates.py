"""Numbers and names the candidates.   python3 candidates.py      writes bank/candidates.json, bank/candidates.csv, bank/yesno.csv and bank/excluded.csv

bank/cuts.json and bank/pairs.csv give every pair of a series and a date that has fifteen cuts. The pairs are sorted by the code of the series and by the date and numbered from 1.
The questions with the answer yes or no keep the order of bank/binary.json and are numbered from 1 as well, with the letter Y before the number."""
import csv, datetime as D, json
from collections import Counter
from bank import COMMIT, OUT
SOURCE = f"https://github.com/forecastingresearch/forecastbench-datasets/blob/{COMMIT}/datasets/question_sets/"
WORDS = {"Percent": " per cent", "Number": "", "U.S. Dollars": " US dollars", "Millions of U.S. Dollars": " million US dollars", "Billions of U.S. Dollars": " billion US dollars", "Billions of US Dollars": " billion US dollars", "Billions of Dollars": " billion US dollars",
         "Millions of Euros": " million euros", "Dollars per Barrel": " US dollars per barrel", "Dollars per Gallon": " US dollars per gallon", "Dollars per Million BTU": " US dollars per million BTU", "Canadian Dollars to One U.S. Dollar": " Canadian dollars per US dollar",
         "Chinese Yuan Renminbi to One U.S. Dollar": " yuan per US dollar", "Japanese Yen to One U.S. Dollar": " yen per US dollar", "South Korean Won to One U.S. Dollar": " won per US dollar", "Mexican Pesos to One U.S. Dollar": " pesos per US dollar", "U.S. Dollars to One Euro": " US dollars per euro", "U.S. Dollars to One U.K. Pound Sterling": " US dollars per pound"}
def words(unit):
    """The unit as printed after a number. An index has no unit."""
    if unit in WORDS: return WORDS[unit]
    if unit.startswith("Index"): return ""
    if unit.endswith(" per euro"): return " " + unit
    raise ValueError(unit)
def date(s): d = D.date.fromisoformat(s); return f"{d.day} {d:%B %Y}"
def page(key):
    """The official page of the series."""
    office, rest = key.split("/", 1); return f"https://fred.stlouisfed.org/series/{rest}" if office == "FRED" else "https://data.ecb.europa.eu/data/datasets/{0}/{0}.{1}".format(*rest.split("/"))
def second(key):
    """The second address of a series: DBnomics holds a copy of the series of the European Central Bank. For the series of FRED no second source is used."""
    return None if key.startswith("FRED/") else f"https://api.db.nomics.world/v22/series/{key}?observations=1&format=json"
def build():
    series, past = json.load(open(OUT + "series.json")), json.load(open(OUT + "cuts.json")); rows, out = [], []
    name = lambda k: series[k]["title"].strip().rstrip("."); twice = {t for t, n in Counter(name(k) for k in series).items() if n > 1}      # two series of one title are told apart by their codes
    for r in csv.DictReader(open(OUT + "pairs.csv")):
        k, d = r["series"], r["date"]; p = past[k]
        if "excluded" in p: continue
        c = p["dates"][d]
        if "excluded" in c: out.append([k, d, c["excluded"]]); continue
        s = series[k]; title = name(k) + (f" ({k.split('/', 1)[1]})" if name(k) in twice else "")
        rows.append(dict(id=len(rows) + 1, question=f"{title}, on {date(d)}", title=title, series=k, date=d, unit=s["unit"], words=words(s["unit"]), office=s["office"], decimals=c["decimals"], cuts=[x + 0 for x in c["cuts"]],      # -0.0 becomes 0.0
                         days=c["days"], changes=c["changes"], spread=c["spread"],
                         last=p["last"], last_value=p["last_value"], page=page(k), address=p["address"], sha256=p["sha256"], read_at=p["read_at"], second=second(k), sets=r["sets"].split()))
    out += [[k, "", p["excluded"]] for k, p in sorted(past.items()) if "excluded" in p]
    yes = [dict(id=i, **q) for i, q in enumerate(json.load(open(OUT + "binary.json")), 1)]; assert len({(r["series"], r["date"]) for r in rows}) == len(rows)
    return rows, yes, out
def write():
    rows, yes, out = build(); table = lambda f: csv.writer(f, lineterminator="\n")
    with open(OUT + "candidates.json", "w") as f: f.write("[\n" + ",\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n]\n")
    with open(OUT + "candidates.csv", "w") as f:
        w = table(f); w.writerow(["id", "question", "unit", "series", "date", "page", "question_set", "last", "last_value", "changes", "spread"] + [f"cut{i}" for i in range(1, 16)])
        w.writerows([r["id"], r["question"], r["unit"], r["series"], r["date"], r["page"], SOURCE + r["sets"][0] + "-llm.json", r["last"], r["last_value"], r["changes"], r["spread"], *r["cuts"]] for r in rows)
    with open(OUT + "yesno.csv", "w") as f:
        w = table(f); w.writerow(["id", "question", "closes", "page", "question_set", "estimate", "estimate_of", "number"]); w.writerows([f"Y{q['id']}", q["question"], q["closes"], q["link"], SOURCE + q["set"] + "-llm.json", q["estimate"], q["estimate_of"], int(q["number"])] for q in yes)
    with open(OUT + "excluded.csv", "w") as f: w = table(f); w.writerow(["series", "date", "reason"]); w.writerows(out)
    print(len(rows), "candidates from", len({r["series"] for r in rows}), "series;", len(yes), "questions with the answer yes or no;", sum(not o[1] for o in out), "series and", sum(bool(o[1]) for o in out), "single dates without cuts")
if __name__ == "__main__": write()
