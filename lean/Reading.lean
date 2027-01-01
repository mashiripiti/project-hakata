import Hakata
import Falls
import Questions
import YesNo
import Lean.Data.Json
/-! The program of the reading. `lean --run Reading.lean table` prints all readings of all candidates.
`lean --run Reading.lean picked.json throw.json` prints the readings of one execution. -/
open Hakata

/-- The sentence. Its form is fixed. -/
def sentence (q : Question) (place : Nat) (t : Tablets) : String :=
  let r := read place t
  match falls.find? (·.range == r) with
  | some f => s!"{q.text}: {rangeInWords q r}. The fall is {f.name} ({f.meaning})."
  | none => ""

/-- Each range has an entry in the table of names, so the sentence is never empty. -/
theorem fall_exists (place : Nat) (t : Tablets) : (falls.find? (·.range == read place t)).isSome := by
  have key : ∀ t ∈ Tablets.all, (falls.find? (·.range == read 0 t)).isSome ∧ (falls.find? (·.range == read 1 t)).isSome := by decide
  have k := key t (all_complete t)
  rw [read_parity]
  rcases Nat.mod_two_eq_zero_or_one place with p | p <;> rw [p]
  · exact k.1
  · exact k.2

def bits? (s : String) : Option Tablets :=
  match s.toList with
  | [a, b, c, d] => if [a, b, c, d].all (fun x => x == '0' || x == '1') then some ⟨a == '1', b == '1', c == '1', d == '1'⟩ else none
  | _ => none

def probabilityInWords (r : Nat) : String := s!"yes with probability {numerator r}/32"

def sentenceYesNo (text : String) (place : Nat) (t : Tablets) : String :=
  let r := read place t
  match falls.find? (·.range == r) with
  | some f => s!"{text}: {probabilityInWords r}. The fall is {f.name} ({f.meaning})."
  | none => ""

def line (q : Question) (place : Nat) (raw : String) (t : Tablets) : String := s!"{place}\t{q.id}\t{raw}\t{read place t}\t{sentence q place t}"
def lineYesNo (q : Nat × String) (place : Nat) (raw : String) (t : Tablets) : String := s!"{place}\tY{q.1}\t{raw}\t{read place t}\t{sentenceYesNo q.2 place t}"

def table : IO Unit := do
  for place in [1, 2] do
    for t in Tablets.all do
      let b := fun x => if x then "1" else "0"
      let raw := b t.chitokwadzima ++ b t.kwami ++ b t.chirume ++ b t.nhokwara
      for q in questions do IO.println (line q place raw t)
      for q in yesno do IO.println (lineYesNo q place raw t)

def reading (picked thrown : String) : IO Unit := do
  let get := fun (f : String) => do IO.ofExcept (Lean.Json.parse (← IO.FS.readFile f))
  let numbers ← IO.ofExcept ((← get picked).getObjValAs? (Array Nat) "numbers")
  let others ← IO.ofExcept ((← get picked).getObjValAs? (Array Nat) "yesno")
  let shots ← IO.ofExcept ((← get thrown).getObjValAs? (Array Lean.Json) "falls")
  if numbers.size != 300 || others.size != yesno.length || shots.size != numbers.size + others.size then throw (IO.userError "The number of questions and the number of falls differ.")
  for i in [0:shots.size] do
    let raw ← IO.ofExcept (shots[i]!.getObjValAs? String "measured")
    let some t := bits? raw | throw (IO.userError s!"No fall at place {i + 1}.")
    if i < numbers.size then
      match questions.find? (·.id == numbers[i]!) with
      | some q => IO.println (line q (i + 1) raw t)
      | none => throw (IO.userError s!"No question at place {i + 1}.")
    else
      match yesno.find? (·.1 == others[i - numbers.size]!) with
      | some q => IO.println (lineYesNo q (i + 1) raw t)
      | none => throw (IO.userError s!"No question at place {i + 1}.")

def main (args : List String) : IO Unit :=
  match args with
  | ["table"] => table
  | [p, t] => reading p t
  | _ => IO.println "lean --run Reading.lean table | picked.json throw.json"
