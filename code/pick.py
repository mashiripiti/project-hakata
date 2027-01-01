"""Selection and order of the questions. Two public random numbers, a pulse of the NIST beacon at the moment and a round of the drand network five minutes later, neither of which existed when these files went
public, put all candidates in random order (beacons.py). The first 300 of them in that order that satisfy the rule of the series are the questions on numbers. They take the places 1 to 300; the questions with
the answer yes or no, all of them, follow in random order from place 301. Shot i of the execution answers the question at place i.
The moment is the first full hour, Universal Time, that comes at least thirty minutes after the files went public, according to the log of GitHub.
  python3 pick.py          computes the order if the moment has passed
  python3 pick.py --wait   waits for the moment first, if it comes within five hours"""
import datetime as D, hashlib, http.client, json, os, sys, time, urllib.error, urllib.request
from beacons import LATER, drand, joined, nist
HERE = os.path.dirname(os.path.abspath(__file__)); L = os.path.join(HERE, "../locked/")
UTC = D.timezone.utc
NOTICE = D.timedelta(minutes=30)          # minimum interval between publication and pulse
WAIT = D.timedelta(hours=1)               # this interval after the time of the second number, one number alone is sufficient; if both are missing, the moment is postponed by one day
NUMBER = 300                              # questions on numbers
PER, APART = 2, 92                        # at most two questions on one series, their dates at least 92 days apart

def slot(public):
    t = public + NOTICE; h = t.replace(minute=0, second=0, microsecond=0)
    return h if h == t else h + D.timedelta(hours=1)

def order(value, ids, letter=""):
    """The numbers in the order of SHA-256(value | number)."""
    return sorted(ids, key=lambda i: hashlib.sha256(f"{value}|{letter}{i}".encode()).hexdigest())

def pick(value, candidates):
    """The first 300 candidates in random order, without those that would be a third question on a series or lie less than 92 days from an earlier one on it."""
    by = {q["id"]: q for q in candidates}; held, out = {}, []
    for i in order(value, by):
        k, t = by[i]["series"], D.date.fromisoformat(by[i]["date"]).toordinal(); have = held.setdefault(k, [])
        if len(have) < PER and all(abs(t - u) >= APART for u in have): have.append(t); out.append(i)
        if len(out) == NUMBER: return out
    raise SystemExit(f"Only {len(out)} candidates satisfy the rule of the series.")

def control(value, n):
    """The control arm: one fall for each place, computed from the same value without a quantum computer."""
    return [1 + int(hashlib.sha256(f"control|{value}|{i}".encode()).hexdigest(), 16) % 16 for i in range(1, n + 1)]

def get(u):
    h = {"User-Agent": "project-hakata"}; key = os.environ.get("GITHUB_TOKEN")
    if key and u.startswith("https://api.github.com/"): h["Authorization"] = "Bearer " + key   # avoids the limit for anonymous requests
    return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=30))
def when(s): return D.datetime.fromisoformat(s.replace("Z", "+00:00"))
def raw(repo, commit):
    u = f"https://raw.githubusercontent.com/{repo}/{commit}/locked/SHA256SUMS"
    try: return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "project-hakata"}), timeout=30).read().decode()
    except urllib.error.HTTPError as e:
        if e.code != 404: raise       # only "not found" means that the commit has no such file; a passing refusal is requested again
        return ""
def went_public():
    """The time at which GitHub first received these SHA-256 values, according to GitHub and not to the date stated in a commit.
    The time of an earlier version does not apply to a later one, because a change of a fixed file changes the values."""
    repo = os.environ.get("GITHUB_REPOSITORY")
    if not repo: raise SystemExit("The time of publication is known only on GitHub. No order is computed here.")
    api = f"https://api.github.com/repos/{repo}/"; mine = open(L + "SHA256SUMS").read(); ev = [e for p in (1, 2, 3) for e in get(f"{api}events?per_page=100&page={p}")]
    opened = [when(e["created_at"]) for e in ev if e["type"] == "PublicEvent"]
    came = [(when(e["created_at"]), e["payload"].get("head")) for e in ev if e["type"] == "PushEvent" and e["payload"].get("ref") == "refs/heads/main"]
    came += [(when(r["created_at"]), r["head_sha"]) for r in get(f"{api}actions/runs?event=push&branch=main&per_page=100")["workflow_runs"]]     # the same pushes in a second log of GitHub
    first = None
    for t, commit in sorted(came, reverse=True):       # from the latest backwards while the SHA-256 values are the same
        if not commit or raw(repo, commit) != mine: break
        first = t
    if not first or get(api[:-1]).get("private") is not False: raise SystemExit("The log of GitHub does not yet show these files as public. No order is computed.")
    return max([first] + opened)    # for a repository that was private before, the time of its latest opening counts

def value_at(s, now):
    """The value of the moment s, or of the same hour on the first later day on which at least one beacon answered."""
    while now >= s + LATER:
        raw = [x for x in (nist(s), drand(s + LATER)) if x]
        if len(raw) == 2 or raw and now >= s + LATER + WAIT: return s, joined(raw), " and ".join(f"{x['beacon']} {x['number']}, {x['time']}" for x in raw), raw
        if raw or now < s + LATER + WAIT: raise SystemExit("The values of both beacons for this moment are not yet available. One hour after the second, one of them is sufficient.")
        print(f"Neither beacon gave a value for {s:%d %B %H:%M} UTC. The moment is postponed by one day."); s += D.timedelta(days=1)
    raise SystemExit(f"The next moment is {s:%d %B %H:%M} UTC.")

if __name__ == "__main__":
    out = L + "picked.json"
    if os.path.exists(out): print("The order has already been computed. It is computed once."); sys.exit()
    wait = "--wait" in sys.argv
    while True:
        try:
            public = went_public(); s = slot(public); now = D.datetime.now(UTC)
            if now < s + LATER:
                print(f"Public since {public:%d %B %H:%M:%S} UTC. The order comes from the pulse of {s:%d %B %H:%M} UTC and the round of drand five minutes later, which are not both available yet.", flush=True)
                if not wait or s - now > D.timedelta(hours=5): sys.exit()
                time.sleep((s + LATER - now).total_seconds() + 20); continue
            s, value, src, raw_answers = value_at(s, now); break
        except (SystemExit, OSError, ValueError, http.client.HTTPException) as e:      # the log of GitHub or a beacon is delayed, refused or incomplete: requested again every minute
            if not wait or isinstance(e, SystemExit) and not e.code: raise
            print(e, flush=True); time.sleep(60)
    bank = lambda f: json.load(open(HERE + "/../bank/" + f)); numbers = pick(value, bank("candidates.json")); yes = order(value, range(1, len(bank("binary.json")) + 1), "Y")
    json.dump({"source": src, "pulse_time": s.isoformat(), "files_public_since": public.isoformat(), "beacons": raw_answers, "value": value, "numbers": numbers, "yesno": yes, "control": control(value, len(numbers) + len(yes))}, open(out, "w"), indent=1); print(src)
