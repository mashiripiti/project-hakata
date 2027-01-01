"""Two independent checks of pool/hakata.dmn, the reading as a decision table. Requirements: pip install z3-solver SpiffWorkflow
1. SpiffWorkflow, a DMN engine, evaluates the table for all 32 cases; the result must equal that of read.py.
2. Z3, a solver independent of Lean, searches the same table for a case without a row, a case with two rows, two configurations
   with one range, and a row that differs from the sum. For each candidate it searches for a number in no
   range or in two ranges. The required result is that none exists ("unsat")."""
import os
from lxml import etree
import z3
from SpiffWorkflow.dmn.parser.DMNParser import DMNParser
from SpiffWorkflow.dmn.engine.DMNEngine import DMNEngine
from bands import HERE, band_of_fall
from read import CANDIDATES, FALLS, fall, probability
from build_dmn import T, build
F = os.path.join(HERE, "../pool/hakata.dmn"); assert open(F).read() == build()
NS = {"d": "https://www.omg.org/spec/DMN/20191111/MODEL/"}; tree = etree.parse(F)
rows = [[c.text for c in r.xpath("./d:inputEntry/d:text|./d:outputEntry/d:text", namespaces=NS)] for r in tree.xpath("//d:rule", namespaces=NS)]; assert len(rows) == 32

node = tree.getroot(); p = DMNParser(None, node, {"dmn": NS["d"]}, filename=F); p.parse()
class Task:                                       # the minimal workflow that the engine requires
    def __init__(self, data):
        from SpiffWorkflow.bpmn.script_engine import PythonScriptEngine
        self.data = data; self.workflow = type("W", (), {"script_engine": PythonScriptEngine()})()
engine = DMNEngine(p.decision.decisionTables[0])
for place in (1, 2):
    for i in range(16):
        raw = f"{i:04b}"; got = engine.result(Task({"place": "odd" if place % 2 else "even", **{t: int(b) for t, b in zip(T, raw)}}))
        r = band_of_fall(*fall(place, raw)); assert (got["range"], got["fall"], got["meaning"], got["probability"]) == (r, *FALLS[r], probability(r)), (raw, got)
print("DMN engine: all 32 cases give the published reading")

even = z3.Bool("even"); b = z3.Bools(" ".join(T)); one = lambda x: z3.If(x, 1, 0)
hit = [z3.And(even == (r[0] == '"even"'), *[x == (v == "1") for x, v in zip(b, r[1:5])]) for r in rows]; rng = [int(r[5]) for r in rows]
def none(claim, *bad):
    s = z3.Solver(); s.add(*bad); assert s.check() == z3.unsat, (claim, s.model()); print("Z3: no", claim)
none("case without a row", z3.Not(z3.Or(hit)))
none("case with two rows", z3.Or([z3.And(hit[i], hit[j]) for i in range(32) for j in range(i)]))
none("row that differs from the sum 8, 4, 2, 1 and 1 more", z3.Or([z3.And(h, sum(w * one(z3.Xor(x, even)) for w, x in zip((8, 4, 2, 1), b)) + 1 != r) for h, r in zip(hit, rng)]))
none("two falls with one range", z3.Or([z3.And(hit[i], z3.BoolVal(rng[i] == rng[j] and rows[i][0] == rows[j][0])) for i in range(32) for j in range(i)]))
x = z3.Real("x"); pool = CANDIDATES
for q in pool:
    c = [z3.RealVal(repr(v)) for v in q["cuts"]]; R = [x <= c[0]] + [z3.And(x > c[i], x <= c[i + 1]) for i in range(14)] + [x > c[14]]
    s = z3.Solver(); s.add(z3.Not(z3.PbEq([(r, 1) for r in R], 1))); assert s.check() == z3.unsat, q["id"]
print("Z3: no number, in any of the", len(pool), "candidates, that lies in no range or in two")
