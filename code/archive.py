"""The monthly version. On the first day of each month the state of the repository is published as a release on GitHub, and Zenodo archives each release.
The program writes the number, the title and the text of the version. It reads the files of the study and changes none of them.
  python3 archive.py DIRECTORY             writes DIRECTORY/version.json and DIRECTORY/text.md; no version if no file outside ledger/ has changed since the last one
  python3 archive.py DIRECTORY --record    adds the line of this month to ledger/versions.csv
  python3 archive.py --selftest            without the repository"""
import csv, datetime as D, glob, hashlib, json, os, re, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); LIST = os.path.join(ROOT, "ledger", "versions.csv"); HEAD = ["date", "version", "questions_observed", "ledger_entry", "state"]
git = lambda *a: subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True, check=True).stdout.strip()
load = lambda f: json.load(open(os.path.join(ROOT, f)))
def following(tags):
    """The last version 1.x.0 among the tags and the number of the next one."""
    x = max([int(m[1]) for t in tags if (m := re.fullmatch(r"v1\.(\d+)\.0", t))], default=None); return (None, "1.0.0") if x is None else (f"1.{x}.0", f"1.{x + 1}.0")
def count(rows, numbers, yesno):
    """Observed questions of each part, and those without a usable value."""
    got = {r["id"]: r["value"] for r in rows}; n = [str(i) for i in numbers if str(i) in got]; y = [f"Y{i}" for i in yesno if f"Y{i}" in got]
    return len(n), len(y), sum(got[i] in ("void", "excluded") for i in n + y)
def text(day, version, last, n, y, void, N, Y, entry, changed):
    date = f"{day.day} {day:%B %Y}"; stamp = f"confirmed in Bitcoin block {entry['bitcoin_block']}" if entry["bitcoin_block"] else "not yet confirmed in the Bitcoin blockchain"
    title = f"Version {version}: {n + y} of {N + Y} questions observed, {date}"
    body = [f"State of Project Hakata on {date}.", f"Questions with an observation: {n + y} of {N + Y}. On published numbers: {n} of {N}. With the answer yes or no: {y} of {Y}. Without a usable value (void or excluded), counted above: {void}.",
            f"Last entry of the ledger: {entry['entry']}, \"{entry['what']}\", written {entry['written']}, SHA-256 {entry['fingerprint']}, {stamp}.",
            f"Files changed since version {last}, without the ledger: {len(changed)}." + ("" if not changed else " " + ", ".join(f"`{f}`" for f in changed[:12]) + (f" and {len(changed) - 12} more." if len(changed) > 12 else ".")),
            "This text is written by a program, `code/archive.py`. Website: https://project-hakata.pages.dev"]
    return title, "\n\n".join(body) + "\n"
def main(out):
    last, version = following(git("tag", "--list").split()); day = D.datetime.now(D.timezone.utc).date()
    assert last, "there is no version 1.0.0"
    changed = git("diff", "--name-only", f"v{last}", "HEAD", "--", ".", ":(exclude)ledger").split("\n"); changed = [f for f in changed if f]
    p = load("locked/picked.json"); f = os.path.join(ROOT, "results", "readings.csv"); rows = list(csv.DictReader(open(f))) if os.path.exists(f) else []
    n, y, void = count(rows, p["numbers"], p["yesno"]); entry = load("ledger/index.json")[-1]; file = sorted(glob.glob(os.path.join(ROOT, "ledger", "[0-9]*.json")))[-1]
    assert hashlib.sha256(open(file, "rb").read()).hexdigest() == entry["fingerprint"], "the index of the ledger is not complete"
    title, body = text(day, version, last, n, y, void, len(p["numbers"]), len(p["yesno"]), entry, changed)
    v = dict(new=bool(changed), version=version, title=title, date=day.isoformat(), observed=n + y, entry=entry["entry"]); os.makedirs(out, exist_ok=True)
    json.dump(v, open(os.path.join(out, "version.json"), "w"), indent=1); open(os.path.join(out, "text.md"), "w").write(body); print(title if changed else f"No file has changed since version {last}: no new version."); print(body)
def record(out):
    v = json.load(open(os.path.join(out, "version.json"))); old = list(csv.reader(open(LIST))) if os.path.exists(LIST) else [HEAD]
    row = [v["date"], v["version"] if v["new"] else "", str(v["observed"]), str(v["entry"]), "version" if v["new"] else "no change"]
    if v["new"]: old = [r for r in old if r[1] != v["version"]]            # the line of an attempt that made no release
    with open(LIST, "w", newline="") as h: csv.writer(h, lineterminator="\n").writerows(old + [row])
def selftest():
    assert following(["v1.0.0"]) == ("1.0.0", "1.1.0") and following(["v1.9.0", "v1.10.0", "v2", "x"]) == ("1.10.0", "1.11.0") and following([]) == (None, "1.0.0")
    assert count([dict(id="12", value="3.4"), dict(id="Y2", value="1"), dict(id="Y3", value="void"), dict(id="99", value="1")], [12, 7], [2, 3]) == (1, 2, 1)
    e = dict(entry=9, what="Values read", written="2027-02-01T07:20:00+00:00", fingerprint="ab", bitcoin_block=None); t, b = text(D.date(2027, 2, 1), "1.1.0", "1.0.0", 1, 2, 1, 300, 257, e, ["results/readings.csv"])
    assert t == "Version 1.1.0: 3 of 557 questions observed, 1 February 2027" and "not yet confirmed" in b and "without the ledger: 1. `results/readings.csv`." in b; print("the numbers, the count and the text of a version are right")
if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    selftest() if a[0] == "--selftest" else record(a[0]) if "--record" in a else main(a[0])
