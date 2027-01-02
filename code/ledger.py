"""The public record. After each step a numbered entry states the SHA-256 value of each file, the cause of the step and the SHA-256 value
of the entry before it. A change or a later insertion of an entry therefore invalidates all entries that follow. Each entry receives a time stamp
of OpenTimestamps in the Bitcoin blockchain.
  python3 ledger.py "Name of the step"  adds an entry if a file has changed, and requests its time stamp
  python3 ledger.py --upgrade           completes the time stamps that Bitcoin has confirmed, usually after some hours
  python3 ledger.py --check             verifies the chain and the files"""
import datetime as D, glob, hashlib, json, os, re, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); LEDGER = os.path.join(ROOT, "ledger")
WATCH = ["RULES.md", "DEVIATIONS.md", "AGENTS.md", "REPORTING.md", "delimitations/*.md", "bank/*", "pool/*", "lean/*.lean", "lean/lean-toolchain", "code/*.py", "code/*.sh", "code/*.js", "code/*.txt", "code/*.pem", "code/*.json", ".github/workflows/*.yml", "locked/*", "results/*", "results/raw/*"]
sha = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest()
entries = lambda: sorted(glob.glob(LEDGER + "/[0-9]*.json"))
def files(): return {os.path.relpath(f, ROOT): sha(f) for w in WATCH for f in sorted(glob.glob(os.path.join(ROOT, w))) if os.path.isfile(f) and "rehearsal_" not in f}
def ots(*a): return subprocess.run(["ots", *a], capture_output=True, text=True)
def add(what):
    old = entries(); now = files(); last = json.load(open(old[-1])) if old else None
    if last and last["files"] == now: return print("no change since the last entry")
    e = os.environ; was = last["files"] if last else {}
    d = dict(entry=len(old) + 1, what=what, written=D.datetime.now(D.timezone.utc).isoformat(timespec="seconds"), set_off_by=e.get("GITHUB_EVENT_NAME", "by hand"), commit=e.get("GITHUB_SHA"),
             run=f"{e['GITHUB_SERVER_URL']}/{e['GITHUB_REPOSITORY']}/actions/runs/{e['GITHUB_RUN_ID']}" if "GITHUB_RUN_ID" in e else None,
             changed=sorted(k for k in now if was.get(k) != now[k]), removed=sorted(k for k in was if k not in now), previous=sha(old[-1]) if old else None, files=now)
    os.makedirs(LEDGER, exist_ok=True); json.dump(d, open(f"{LEDGER}/{d['entry']:04d}.json", "w"), indent=1); print("entry", d["entry"], what)
def stamp():
    for f in entries():
        if os.path.exists(f + ".ots"): continue
        r = ots("stamp", f); print("stamp", os.path.basename(f), "requested" if os.path.exists(f + ".ots") else "not given, will be requested again: " + r.stderr.strip()[-200:])
def height(f):
    if not os.path.exists(f + ".ots"): return None
    h = [int(x) for x in re.findall(r"BitcoinBlockHeaderAttestation\((\d+)\)", ots("info", f + ".ots").stdout)]; return min(h) if h else None
def upgrade():
    for f in entries():
        if os.path.exists(f + ".ots") and height(f) is None: ots("upgrade", f + ".ots")
        if os.path.exists(f + ".ots.bak"): os.remove(f + ".ots.bak")
def index():
    out = []
    for f in entries():
        d = json.load(open(f)); h = height(f)
        out.append({**{k: d[k] for k in ("entry", "what", "written", "set_off_by", "commit", "run", "changed")}, "fingerprint": sha(f), "previous": d["previous"], "stamp": "confirmed" if h else "pending" if os.path.exists(f + ".ots") else "not asked", "bitcoin_block": h})
    json.dump(out, open(LEDGER + "/index.json", "w"), indent=1)
def check():
    prev = None
    for i, f in enumerate(entries(), 1):
        d = json.load(open(f)); assert d["entry"] == i and d["previous"] == prev, f"the chain breaks at entry {i}"; prev = sha(f)
    assert not entries() or json.load(open(entries()[-1]))["files"] == files(), "a file has changed since the last entry"
    print("the chain is intact,", len(entries()), "entries")
if __name__ == "__main__":
    a = sys.argv[1]
    if a == "--check": check()
    else:
        if a != "--upgrade": add(a)
        stamp(); upgrade(); index()
