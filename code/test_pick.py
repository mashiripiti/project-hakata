"""Test of the moment for different times of publication, and of the cases: both beacons, one of them, an invalid signature, none."""
import beacons, copy, datetime as D, hashlib, json, pick
u = lambda d, h, m=0, mo=1, y=2027: D.datetime(y, mo, d, h, m, tzinfo=D.timezone.utc)
for pub, want in ((u(31, 23, 30, 12, 2026), u(1, 0)), (u(1, 17, 30), u(1, 18)), (u(1, 17, 31), u(1, 19)), (u(1, 17, 0), u(1, 18)), (u(1, 23, 59), u(2, 1)), (u(28, 23, 31, 2), u(1, 1, 0, 3))): assert pick.slot(pub) == want, (pub, pick.slot(pub))
real = json.load(open(pick.HERE + "/beacons-example.json")); A, B = real["nist"]["pulse"]["outputValue"], real["drand"]["signature"]      # the published values for 1 January 2027, 06:00 and 06:05 UTC
def serve(nist=real["nist"], drand=real["drand"]):
    def r(url):
        x = nist if "nist" in url and "1798783200000" in url else drand if url.endswith("/35326712") else None
        if x is None: raise OSError("silent")
        return json.dumps(x)
    beacons.read = r
def refused(s, now, word):
    try: pick.value_at(s, now)
    except SystemExit as e: assert word in str(e), e
    else: raise AssertionError
sha = lambda x: hashlib.sha256(x.encode()).hexdigest(); s, soon, late = u(1, 6), u(1, 6, 6), u(1, 7, 5)
serve(); assert pick.value_at(s, soon)[:3] == (s, sha(A + "|" + B), "NIST Randomness Beacon 2.0 2088682, 2027-01-01T06:00:00.000Z and drand quicknet 35326712, 2027-01-01T06:05:00Z"); refused(s, u(1, 6, 4), "next moment")
none = {"round": 0}; serve(nist=None); refused(s, soon, "not yet"); assert pick.value_at(s, late)[1] == sha(B)                 # NIST silent
serve(drand=None); refused(s, soon, "not yet"); assert pick.value_at(s, late)[1] == sha(A)                                      # drand silent
serve(nist=None, drand=None); refused(s, soon, "not yet"); refused(s, late, "02 January 06:00"); refused(s, u(3, 9), "04 January 06:00")      # both silent: the same hour of the next day
serve(); assert pick.value_at(s - D.timedelta(days=1), soon)[0] == s                                                             # the values of that day then count
def bent(where, **k):
    x = copy.deepcopy(real["nist"]); x["pulse"].update(k); return x
flip = lambda h: ("0" if h[0] != "0" else "1") + h[1:]; P = real["nist"]["pulse"]
for k in ("outputValue", "signatureValue", "localRandomValue", "certificateId"): serve(nist=bent(0, **{k: flip(P[k])})); refused(s, soon, "not yet")       # with one changed character the pulse is refused
serve(nist=bent(0, timeStamp="2027-01-01T06:01:00.000Z")); refused(s, soon, "not yet")
serve(drand={"round": 35326712, "signature": "b44679b9a59af2ec876b1a6b1ad52ea9b1615fc3982b19576350f93447cb1125e342b73a8dd2bacbe47e4b6b63ed5e39"}); refused(s, soon, "not yet")   # a valid signature of another round
assert beacons.drand_true(1000, "b44679b9a59af2ec876b1a6b1ad52ea9b1615fc3982b19576350f93447cb1125e342b73a8dd2bacbe47e4b6b63ed5e39")
import io, os, urllib.error, urllib.request; real_open = urllib.request.urlopen
def answer(code):
    def f(r, timeout=0): raise urllib.error.HTTPError(r.full_url, code, "refused", {}, io.BytesIO())
    return f
for code in (403, 429, 500, 502, 503):           # a passing refusal is not read as a commit without the file
    urllib.request.urlopen = answer(code)
    try: pick.raw("a/b", "c"); raise AssertionError
    except urllib.error.HTTPError as e: assert e.code == code
urllib.request.urlopen = answer(404); assert pick.raw("a/b", "c") == ""; urllib.request.urlopen = real_open
import contextlib, runpy, sys, tempfile, shutil                                                                                                # the waiting program continues after refusals and incomplete answers
def waiting(faults):
    """Runs pick.py --wait on a copy, with the given faults of the first requests; returns the computed moment."""
    T = tempfile.mkdtemp(); shutil.copytree(os.path.join(pick.HERE, ".."), T + "/s", ignore=shutil.ignore_patterns(".git", "__pycache__", "results", "picked.json", "throw.json", "job.json")); faults = list(faults); now = D.datetime.now(D.timezone.utc); pub = (now - D.timedelta(hours=3)).replace(minute=5, second=0, microsecond=0)
    def served(r, timeout=0):
        u = r.full_url
        if faults:
            x = faults.pop(0)
            if isinstance(x, int): answer(x)(r)
            return io.BytesIO(x)
        if "raw.githubusercontent" in u: return io.BytesIO(open(T + "/s/locked/SHA256SUMS", "rb").read())
        e = [{"type": "PushEvent", "created_at": t.isoformat(), "payload": {"ref": "refs/heads/main", "head": h}} for t, h in ((pub + D.timedelta(minutes=40), "two"), (pub, "one"))]
        return io.BytesIO(json.dumps((e if u.endswith("page=1") else []) if "/events" in u else {"workflow_runs": []} if "/actions/runs" in u else {"private": False}).encode())
    keep = beacons.nist, beacons.drand, pick.time.sleep, sys.argv, urllib.request.urlopen; b = lambda n, v: lambda s: {"beacon": n, "number": 1, "time": s.isoformat(), "value": v}
    beacons.nist, beacons.drand, pick.time.sleep, sys.argv, urllib.request.urlopen = b("A", "A"), b("B", "b"), lambda s: None, ["pick.py", "--wait"], served; os.environ["GITHUB_REPOSITORY"] = "a/b"
    try:
        with contextlib.redirect_stdout(io.StringIO()): runpy.run_path(T + "/s/code/pick.py", run_name="__main__")
        return D.datetime.fromisoformat(json.load(open(T + "/s/locked/picked.json"))["pulse_time"]) - pub
    finally: beacons.nist, beacons.drand, pick.time.sleep, sys.argv, urllib.request.urlopen = keep; shutil.rmtree(T)
for faults in ((), (502,), (429, 403), (b"[{", 500)): assert waiting(faults) == D.timedelta(minutes=55), faults
os.environ["GITHUB_REPOSITORY"] = "a/b"; mine = open(pick.L + "SHA256SUMS").read()
def github(events, runs, sums, private=False):
    def g(u): return {"private": private} if u.endswith("/a/b") else ([] if "page=2" in u or "page=3" in u else events) if "/events" in u else {"workflow_runs": runs}
    pick.get = g; pick.raw = lambda repo, c: sums.get(c, "")
push = lambda t, c: {"type": "PushEvent", "created_at": t, "payload": {"ref": "refs/heads/main", "head": c}}; opened = {"type": "PublicEvent", "created_at": "2026-12-31T16:52:47Z", "payload": {}}
v1, v2, bot = push("2026-12-31T16:49:00Z", "one"), push("2026-12-31T21:00:00Z", "two"), push("2027-01-01T05:50:00Z", "bot")
github([bot, v2, opened, v1], [], {"one": "old", "two": mine, "bot": mine}); assert pick.went_public() == u(31, 21, 0, 12, 2026)            # the time of the push of these files counts, not that of an earlier one
github([bot, v2, opened, v1], [], {"one": mine, "two": "other", "bot": mine}); assert pick.went_public() == u(1, 5, 50)                       # changed and restored: the last push counts
github([opened, v1], [], {"one": mine}); assert pick.went_public() == u(31, 16, 52, 12, 2026).replace(second=47)                              # pushed while private: the time of the opening counts
github([opened, v1], [{"created_at": "2026-12-31T21:00:07Z", "head_sha": "two"}], {"one": "old", "two": mine}); assert pick.went_public() == u(31, 21, 0, 12, 2026).replace(second=7)   # the log of events is delayed, the log of runs is complete
github([v2], [], {"two": mine}); assert pick.went_public() == u(31, 21, 0, 12, 2026)                                                          # a repository that was public from its creation
for ev, hidden in (([opened, v1], False), ([v2], True)):
    github(ev, [], {"one": "old", "two": mine}, hidden)
    try: pick.went_public(); raise AssertionError
    except SystemExit: pass
print("pick PASS")
