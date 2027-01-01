import Hakata
import Lean.Data.Json
/-! The interval of an observed value. `lean --run World.lean values.json` reads a list of `{ "id", "cuts", "value" }`, all integers
in units of the last decimal, and prints the interval of each value. The interval is `rangeOf`; `covered` and `no_overlap` in
Hakata.lean prove that it contains the value and is unique if the cuts are strictly increasing. This condition is checked for each question. -/
open Hakata

/-- Tests whether the cuts are strictly increasing, the condition of the theorems. -/
def rises (cs : List Int) : Bool := (cs.zip (cs.drop 1)).all fun p => decide (p.1 < p.2)

def main (args : List String) : IO Unit := do
  let some f := args.head? | throw (IO.userError "lean --run World.lean values.json")
  let list ← IO.ofExcept (Lean.Json.parse (← IO.FS.readFile f) >>= (·.getArr?))
  for j in list do
    let id ← IO.ofExcept (j.getObjValAs? String "id")
    let cs ← IO.ofExcept (j.getObjValAs? (Array Int) "cuts")
    let x ← IO.ofExcept (j.getObjValAs? Int "value")
    if cs.size != 15 || !rises cs.toList then throw (IO.userError s!"The cuts of {id} do not rise.")
    IO.println s!"{id}\t{rangeOf cs.toList x}"
