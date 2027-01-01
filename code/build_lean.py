"""Writes lean/Questions.lean, lean/YesNo.lean and lean/Falls.lean from bank/candidates.json, bank/binary.json and pool/falls.csv, so that the theorems concern the candidates of the study."""
import csv, json, os
from decimal import Decimal
from bands import HERE
P = HERE + "/../"; s = lambda t: '"' + t.replace("\\", "\\\\").replace('"', '\\"') + '"'; SIZE = 25
def questions():
    """The candidates in parts of 25. For each part Lean computes that the cuts rise; the theorem on all candidates follows from the parts by halves."""
    pool = json.load(open(P + "bank/candidates.json")); parts = [pool[i:i + SIZE] for i in range(0, len(pool), SIZE)]; out = ["import Hakata", "/-! Written by code/build_lean.py from bank/candidates.json. Do not edit. -/", "namespace Hakata", "", "def Sound (q : Question) : Prop := q.cuts.length = 15 ∧ Rising q.cuts", "instance (q : Question) : Decidable (Sound q) := inferInstanceAs (Decidable (_ ∧ _))", "",
      "theorem joined {a b : List Question} (h : ∀ q ∈ a, Sound q) (k : ∀ q ∈ b, Sound q) : ∀ q ∈ a ++ b, Sound q := fun q m => (List.mem_append.mp m).elim (h q) (k q)", ""]
    for n, rows in enumerate(parts, 1):
        text = [f'  ⟨{q["id"]}, {s(q["question"])}, {s(q["words"])}, {q["decimals"]}, {[int(Decimal(repr(x)).scaleb(q["decimals"])) for x in q["cuts"]]}⟩' for q in rows]
        out += [f"def part{n} : List Question := [", ",\n".join(text) + "]", f"theorem part{n}_sound : ∀ q ∈ part{n}, Sound q := by decide", ""]
    def tree(a, b): return (f"part{a}", f"part{a}_sound") if b - a == 1 else (lambda l, r: (f"({l[0]} ++ {r[0]})", f"(joined {l[1]} {r[1]})"))(tree(a, (a + b) // 2), tree((a + b) // 2, b))
    def size(a, b): return sum(len(p) for p in parts[a - 1:b - 1])
    q, h = tree(1, len(parts) + 1); return "\n".join(out + [f"def questions : List Question := {q}", "", f"/-- Every one of the {len(pool)} candidates has fifteen cuts, and they rise. So `exactly_one_range` holds for each of them. -/", "theorem all_rise : ∀ q ∈ questions, q.cuts.length = 15 ∧ Rising q.cuts :=", f"  {h}", "",
      *[f"theorem part{n}_length : part{n}.length = {len(p)} := by decide" for n, p in enumerate(parts, 1)], f"theorem number_of_questions : questions.length = {len(pool)} := by", "  simp only [questions, List.length_append, " + ", ".join(f"part{n}_length" for n in range(1, len(parts) + 1)) + "]", "", "end Hakata", ""])
def yesno():
    rows = json.load(open(P + "bank/binary.json")); return "\n".join(["/-! Written by code/build_lean.py from bank/binary.json. Do not edit. -/", "namespace Hakata", "", "/-- The questions with the answer yes or no: number and text. -/", "def yesno : List (Nat × String) := [", ",\n".join(f'  ({i}, {s(q["question"])})' for i, q in enumerate(rows, 1)) + "]", "", "end Hakata", ""])
def falls():
    r = list(csv.DictReader(open(P + "pool/falls.csv"))); b = lambda x: "true" if x == "1" else "false"
    return "\n".join(["import Hakata", "/-! Written by code/build_lean.py from pool/falls.csv. Do not edit. -/", "namespace Hakata", "", "structure Fall where", "  range : Nat", "  tablets : Tablets", "  name : String", "  meaning : String", "",
      "/-- The sixteen configurations. Names and meanings: Kalanga, Francistown, from van Binsbergen (1995). -/", "def falls : List Fall := [",
      ",\n".join(f'  ⟨{x["range"]}, ⟨{b(x["Chitokwadzima"])}, {b(x["Kwami"])}, {b(x["Chirume"])}, {b(x["Nhokwara"])}⟩, {s(x["name"])}, {s(x["meaning"])}⟩' for x in r) + "]", "",
      "/-- The table agrees with the sum in each row, and its rows are numbered from 1 to 16. -/", "theorem table_is_the_sum : ∀ f ∈ falls, number f.tablets = f.range := by decide",
      "theorem table_is_complete : falls.map Fall.range = (List.range 16).map (· + 1) := by decide", "/-- The names are distinct. -/", "theorem names_differ : (falls.map Fall.name).Nodup := by decide", "", "end Hakata", ""])
if __name__ == "__main__":
    os.makedirs(P + "lean", exist_ok=True); open(P + "lean/Questions.lean", "w").write(questions()); open(P + "lean/YesNo.lean", "w").write(yesno()); open(P + "lean/Falls.lean", "w").write(falls()); print("written")
