"""Execution on a quantum computer. Four qubits, one Hadamard gate each, are measured in one job. Shot i answers the question at place i, first the 300 questions on numbers,
then all questions with the answer yes or no; 4,000 further shots characterise the device.
  python3 throw.py --rehearsal     pseudorandom bits in place of the device, for tests
  python3 throw.py --send          sends the job to a quantum computer of IBM and records its number before the result is requested (requires IBM_QUANTUM_TOKEN)
  python3 throw.py --real          waits for the result of that job
  python3 throw.py --check         tests the key and the instance; sends no job and uses no machine time
Order of the tablets in each vector: S Chitokwadzima, K Kwami, C Chirume, N Nhokwara."""
import collections, json, os, random, sys, datetime
from bands import HERE, band_of_fall
from pick import NUMBER
from read import YESNO, fall
L = os.path.join(HERE, "../locked/"); N = NUMBER + len(YESNO); TEST = 4000; DAYS = 56          # latest time of the execution after the pulse, in days
DEAD = ("ERROR", "CANCEL", "FAIL")              # states of a job that ended without a result
SECONDS = 120                                  # limit of machine time in seconds, after which IBM cancels the job; the open plan includes 600 seconds in 28 days. Expected: about 2 + 0.00035 (N + TEST) seconds

def service():
    """The account at IBM. IBM_QUANTUM_INSTANCE names the instance; without it an instance of the open plan is used."""
    from qiskit_ibm_runtime import QiskitRuntimeService
    name = os.environ.get("IBM_QUANTUM_INSTANCE"); return QiskitRuntimeService(channel="ibm_quantum_platform", token=os.environ["IBM_QUANTUM_TOKEN"], **({"instance": name} if name else {"plans_preference": ["open"]}))

def falls(raw):
    """Each r is a string of four measured bits in the order S K C N."""
    out = []
    for i, r in enumerate(raw, 1):
        up = fall(i, r); out.append({"measured": r, "open": up, "band": band_of_fall(*up)})
    return out

def pretend(seed):
    g = random.Random(seed); return ["".join(g.choice("01") for _ in range(4)) for _ in range(N)], None, {"machine": f"REHEARSAL, pseudorandom numbers, seed {seed}"}

def send(be=None):
    practice = be is not None; svc = None   # test_quantum.py supplies a noise model of a real device
    if not practice:
        svc = service()
        if os.path.exists(L + "job.json"): return print("The job has already been sent.")
        if datetime.datetime.now(datetime.timezone.utc) > datetime.datetime.fromisoformat(json.load(open(L + "picked.json"))["pulse_time"]) + datetime.timedelta(days=DAYS): raise SystemExit("The latest date for the execution has passed.")
        earlier = [[j.job_id(), str(j.creation_date)] for j in svc.jobs(limit=100)]      # all earlier jobs of this account, for the record
        tag = "hakata-" + json.load(open(L + "picked.json"))["value"][:32]                # identifies the job of this order, also if the record of its number was lost
        mine = [j for j in svc.jobs(limit=20, job_tags=[tag]) if not any(w in str(j.status()).upper() for w in DEAD)]
        if mine: j = min(mine, key=lambda j: str(j.creation_date)); print("The job was sent earlier; its number is recorded now."); return json.dump({"job": j.job_id(), "machine": j.backend().name, "sent": str(j.creation_date), "tag": tag, "earlier_jobs_of_this_account": earlier}, open(L + "job.json", "w"))
    from qiskit import QuantumCircuit
    from qiskit.transpiler import generate_preset_pass_manager
    from qiskit_ibm_runtime import SamplerV2
    if not practice: be = svc.least_busy(simulator=False, operational=True)
    good = {q[0] for q, p in be.target["measure"].items() if p} & {q[0] for q, p in be.target["sx"].items() if p and (p.error or 0) < .01}   # calibrated qubits with a gate error below 0.01
    err = sorted(good, key=lambda q: (be.target["measure"][(q,)].error or 1.0, q))[:4]                   # the four with the lowest readout error
    qc = QuantumCircuit(4); qc.h(range(4)); qc.measure_all()
    isa = generate_preset_pass_manager(1, backend=be, initial_layout=err).run(qc)
    sampler = SamplerV2(mode=be)
    if not practice: sampler.options.max_execution_time = SECONDS; sampler.options.environment.job_tags = [tag]
    job = sampler.run([(isa, None, N + TEST)])          # shots 1 to N are the outcomes of the study; the remaining 4,000 characterise the device
    if not practice: return json.dump({"job": job.job_id(), "machine": be.name, "qubits": err, "sent": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "tag": tag, "earlier_jobs_of_this_account": earlier}, open(L + "job.json", "w"))   # recorded and published before the result is requested
    return split(job, {"machine": be.name, "job": job.job_id(), "qubits": err})

def split(job, meta):
    shots = [x[::-1] for x in job.result()[0].data.meas.get_bitstrings()]; assert len(shots) == N + TEST   # in Qiskit strings qubit 0 is the last character
    return shots[:N], shots[N:], meta

def seconds(job):
    """Machine time in seconds that IBM charged for the job. A missing value never stops the execution or the reading."""
    for ask in (lambda: job.metrics()["usage"]["qpu_charge_time_seconds"], lambda: job.metrics()["usage"]["quantum_seconds"], lambda: job.usage()):
        try:
            v = ask()
            if isinstance(v, (int, float)) and v > 0: return v      # 0 means that IBM has not settled the time yet
        except Exception: pass
    return "not stated by IBM"

def waiting(svc=None):
    if svc is None:
        svc = service()
    meta = json.load(open(L + "job.json")); job = svc.job(meta["job"]); state = str(job.status())
    if any(w in state.upper() for w in DEAD):      # ended without a result: recorded, and a new job may be sent
        with open(L + "failed_jobs.txt", "a") as f: f.write(json.dumps({**meta, "state": state}) + "\n")
        os.remove(L + "job.json"); raise SystemExit(f"Job {meta['job']} ended as {state} without a result. This is recorded. A further call sends a new job.")
    return split(job, {**meta, "machine_seconds_charged": seconds(job)})

def check():
    """Tests the key. Prints nothing of the key or of the identity of the account."""
    if not os.environ.get("IBM_QUANTUM_TOKEN"): raise SystemExit("No key is set.")
    try: svc = service()
    except Exception as e: raise SystemExit("IBM does not accept the key or the name of the instance: " + type(e).__name__) from None
    use = svc.active_instance()
    for i in svc.instances(): print("instance:", i.get("name"), "plan", i.get("plan"), "region", (str(i.get("crn")).split(":") + [""] * 6)[5], "(in use)" if i.get("crn") == use else "")
    for b in svc.backends(simulator=False, operational=True): print("machine:", b.name, b.num_qubits, "qubits, jobs in the queue:", b.status().pending_jobs)
    print("earlier jobs of this account:", len(svc.jobs(limit=100)))
    try: print("machine time of this instance in seconds:", {k: v for k, v in svc.usage().items() if "second" in k})
    except Exception as e: print("machine time: not stated by IBM,", type(e).__name__)

if __name__ == "__main__":
    if "--check" in sys.argv: sys.exit(check())
    live = "--real" in sys.argv or "--send" in sys.argv; out = L + ("throw.json" if live else "rehearsal_throw.json")
    if live and os.path.exists(out): raise SystemExit("The execution is complete. It is not repeated.")
    if live and not os.path.exists(L + "picked.json"): raise SystemExit("The order of the questions is required first.")
    if live and "--send" in sys.argv: sys.exit(send())
    raw, test, meta = waiting() if live else pretend(20261231)
    assert len(raw) == N and all(len(r) == 4 for r in raw)
    meta["written"] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    if test: meta["test_share_of_ones"] = [round(sum(int(s[j]) for s in test) / len(test), 4) for j in range(4)]; meta["test_counts"] = dict(sorted(collections.Counter(test).items())); meta["test_shots_in_order"] = " ".join(test)
    json.dump({**meta, "falls": falls(raw)}, open(out, "w"), separators=(",", ":")); print(meta)
