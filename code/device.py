"""Record of the device, made once, soon after the throw. It reads the finished job again and stores what throw.json does not contain: all shots in order, the times of the run, the options,
the calibration of the machine, and tests for drift and for dependence between shots. It sends no job, uses no machine time and changes no file of the study. It has no part in the decision on H0.
  python3 device.py          writes locked/device.json, once (requires IBM_QUANTUM_TOKEN)
  python3 device.py --time   writes locked/device_time.json when IBM has settled the machine time of the throw"""
import datetime, json, math, os, sys
from throw import L, N, TEST, service
NOW = lambda: datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")

def statistics(s):
    """z-values, about 0 plus or minus 1 by chance: share of ones of each tablet, correlation of a bit with the same bit k shots later, correlation between tablets, first half against second."""
    n = len(s); x = [[int(r[j]) for r in s] for j in range(4)]; m = [sum(v) / n for v in x]; h = n // 2
    def corr(a, b):
        p, q = sum(a) / len(a), sum(b) / len(b); d = math.sqrt(p * (1 - p) * q * (1 - q)); return 0.0 if d == 0 else round(sum((i - p) * (k - q) for i, k in zip(a, b)) / len(a) / d * math.sqrt(len(a)), 2)
    return {"shots": n, "share_of_ones": [round(v, 4) for v in m], "z_share_of_ones": [round((v - .5) * 2 * math.sqrt(n), 2) for v in m], "z_shots_apart": {str(k): [corr(v[:-k], v[k:]) for v in x] for k in (1, 2, 3, 10)},
            "z_between_tablets": {f"{a + 1}-{b + 1}": corr(x[a], x[b]) for a in range(4) for b in range(a + 1, 4)}, "z_first_half_against_second": [round((sum(v[:h]) / h - sum(v[h:]) / (n - h)) * math.sqrt(n), 2) for v in x]}

def few(p, qubits):
    """Of a calibration: its date, the readout error of every qubit, and everything that it states of the four qubits."""
    d = p.to_dict(); q = d["qubits"]
    return {"calibration_dated": str(d["last_update_date"]), "readout_error_of_all_qubits": [next((v["value"] for v in x if v["name"] == "readout_error"), None) for x in q], "the_four_qubits": {str(i): q[i] for i in qubits}, "gates_of_the_four_qubits": [g for g in d["gates"] if g["qubits"] and set(g["qubits"]) <= set(qubits)]}

def record(job, throw, sent):
    res = job.result(); shots = [r[::-1] for r in res[0].data.meas.get_bitstrings()]; assert len(shots) == N + TEST and [f["measured"] for f in throw["falls"]] == shots[:N], "The stored throw differs from the job."
    out = {"job": sent["job"], "machine": sent["machine"], "qubits": sent["qubits"], "sent": sent["sent"], "read": NOW(), "the_stored_throw_equals_the_job": True, "statistics_of_all_shots": statistics(shots), "statistics_of_the_test_shots": statistics(shots[N:]), "shots_in_order": " ".join(shots)}
    some = lambda m: {k: m[k] for k in ("timestamps", "usage", "qiskit_version", "num_circuits", "num_qubits", "num_clops", "circuit_depth") if k in m}          # nothing that names the account
    for name, ask in (("times_and_usage", lambda: some(job.metrics())), ("metadata_of_the_result", lambda: res.metadata), ("options", lambda: job.inputs["options"] if not callable(job.inputs) else job.inputs()["options"]),
                      ("calibration_when_the_job_ran", lambda: few(job.properties(), sent["qubits"])), ("calibration_when_this_was_read", lambda: few(job.backend().properties(refresh=True), sent["qubits"]))):
        try: out[name] = ask()
        except Exception as e: out[name] = "not available: " + type(e).__name__
    return out

if __name__ == "__main__":
    sent = json.load(open(L + "job.json")); timing = "--time" in sys.argv; f = L + ("device_time.json" if timing else "device.json")
    if os.path.exists(f): sys.exit(print("The record exists."))
    job = service().job(sent["job"])
    if timing:
        u = job.metrics().get("usage", {}); v = u.get("qpu_charge_time_seconds", u.get("quantum_seconds"))
        if not v or u.get("status", "complete") != "complete": sys.exit(print("IBM has not settled the machine time yet."))
        out = {"job": sent["job"], "read": NOW(), "machine_seconds_charged": v}
    else: out = record(job, json.load(open(L + "throw.json")), sent)
    json.dump(out, open(f, "w"), default=str, separators=(",", ":")); print({k: v for k, v in out.items() if k.startswith(("stat", "machine", "the_"))})
