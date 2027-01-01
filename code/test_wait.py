"""The queue of IBM can exceed the duration of a run. Both cases are tested with a substitute for the service."""
import json, os, tempfile, types, throw
throw.L = tempfile.mkdtemp() + "/"
class Job:
    def __init__(s, state): s.state = state
    def status(s): return s.state
    def result(s): return [types.SimpleNamespace(data=types.SimpleNamespace(meas=types.SimpleNamespace(get_bitstrings=lambda: ["0001"] * throw.N + ["1000"] * 4000)))]
def put(): json.dump({"job": "j1", "machine": "m", "qubits": [1, 2, 3, 4]}, open(throw.L + "job.json", "w"))
put(); raw, test, meta = throw.waiting(types.SimpleNamespace(job=lambda i: Job("DONE"))); assert raw == ["1000"] * throw.N and test == ["0001"] * 4000 and meta["job"] == "j1" and meta["machine_seconds_charged"] == "not stated by IBM"
assert throw.seconds(types.SimpleNamespace(metrics=lambda: {"usage": {"quantum_seconds": 4}})) == 4 and throw.seconds(types.SimpleNamespace(metrics=lambda: {"usage": {}}, usage=lambda: 3.6)) == 3.6 and throw.seconds(types.SimpleNamespace(metrics=lambda: {"usage": {"quantum_seconds": 0}}, usage=lambda: 0)) == "not stated by IBM"
put()
try: throw.waiting(types.SimpleNamespace(job=lambda i: Job("ERROR"))); raise AssertionError
except SystemExit as e: assert "This is recorded" in str(e) and not os.path.exists(throw.L + "job.json") and "j1" in open(throw.L + "failed_jobs.txt").read()
# the number of the job is recorded before its result, and no second job is sent
import sys
sent = []
class Service:
    def __init__(s, **k): pass
    def jobs(s, limit): return []
    def least_busy(s, **k): raise AssertionError("a second job")
sys.modules["qiskit_ibm_runtime"] = types.SimpleNamespace(QiskitRuntimeService=Service); os.environ["IBM_QUANTUM_TOKEN"] = "none"
put(); throw.send()
# the number was lost before it was recorded: the job is found by its tag, and no other is sent
import datetime
json.dump({"value": "ab" * 32, "pulse_time": datetime.datetime.now(datetime.timezone.utc).isoformat()}, open(throw.L + "picked.json", "w")); os.remove(throw.L + "job.json")
lost = types.SimpleNamespace(job_id=lambda: "lost1", creation_date="2027-01-01 18:03", status=lambda: "QUEUED", backend=lambda: types.SimpleNamespace(name="ibm_x"))
Service.jobs = lambda s, limit, job_tags=None: [lost] if job_tags in (None, ["hakata-" + "ab" * 16]) else []
throw.send(); assert json.load(open(throw.L + "job.json"))["job"] == "lost1"
print("waiting PASS")
