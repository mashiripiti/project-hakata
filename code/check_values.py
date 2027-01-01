"""The interval of each observed value, named by lean/World.lean and by bands.py. Both must agree. Without observations, each cut of each candidate and a value above and below it are used. Requires Lean in the path."""
import csv, json, os, subprocess, sys, tempfile
from decimal import Decimal
from bands import HERE, band_of_value
from read import CANDIDATES
by = {q["id"]: q for q in CANDIDATES}; f = HERE + "/../results/readings.csv"; num = lambda x: Decimal(repr(x))
have = [(int(r["id"]), Decimal(r["value"])) for r in csv.DictReader(open(f)) if r["id"][0] != "Y" and r["value"] != "void"] if os.path.exists(f) else []
cases = have or [(q["id"], num(c) + d) for q in CANDIDATES for c in q["cuts"] for d in (Decimal(0), Decimal("0.0000001"), Decimal("-0.0000001"))]
def whole(x, k): y = x.scaleb(k); assert y == int(y); return int(y)
rows = []
for i, v in cases: c = [num(x) for x in by[i]["cuts"]]; k = max(-x.as_tuple().exponent for x in c + [v] if x.is_finite()); k = max(k, 0); rows.append({"id": str(i), "cuts": [whole(x, k) for x in c], "value": whole(v, k)})
t = tempfile.mktemp(suffix=".json"); json.dump(rows, open(t, "w"))
out = subprocess.run(["lean", "--run", "World.lean", t], cwd=HERE + "/../lean", env={**os.environ, "LEAN_PATH": "."}, capture_output=True, text=True); assert out.returncode == 0, out.stderr
said = [int(l.split("\t")[1]) for l in out.stdout.splitlines()]; assert said == [band_of_value(v, [num(x) for x in by[i]["cuts"]]) for i, v in cases] == [band_of_value(float(v), by[i]["cuts"]) for i, v in cases]
print("Lean and Python name the same interval for", len(cases), "observed values" if have else "constructed values")
