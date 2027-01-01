/-!
# The reading of Project Hakata

This file defines the reading function. Its arguments are four bits and the place of a question; its value is one interval.
It contains definitions and theorems; Lean checks the proof of each theorem.
It uses Lean 4 without a library.

Proved: the reading has exactly one value; it is injective; a configuration can be recovered from its range;
the sixteen ranges of a question cover every possible number and never overlap; a fair throw makes all sixteen equally likely;
the distance used for the score is the ranked probability score.

Not proved, and not provable by these means: the accuracy of the recorded names and meanings, and any relation between configurations and events.
-/

namespace Hakata

/-- The four tablets in the order of the reading. `true` denotes the marked side up. -/
structure Tablets where
  chitokwadzima : Bool
  kwami : Bool
  chirume : Bool
  nhokwara : Bool
  deriving DecidableEq, Repr

namespace Tablets
def all : List Tablets :=
  [false, true].flatMap fun s => [false, true].flatMap fun k => [false, true].flatMap fun c => [false, true].map fun n => ⟨s, k, c, n⟩
def flip (t : Tablets) : Tablets := ⟨!t.chitokwadzima, !t.kwami, !t.chirume, !t.nhokwara⟩
end Tablets

/-- Step 1. At even places of the order all four tablets are inverted. -/
def turn (place : Nat) (t : Tablets) : Tablets := if place % 2 = 0 then t.flip else t

/-- Step 2. The marked sides have the weights 8, 4, 2 and 1. The range is their sum plus 1. -/
def number (t : Tablets) : Nat :=
  8 * t.chitokwadzima.toNat + 4 * t.kwami.toNat + 2 * t.chirume.toNat + t.nhokwara.toNat + 1

/-- The reading function: from the measured bits and the place of the question to a range from 1 to 16. -/
def read (place : Nat) (t : Tablets) : Nat := number (turn place t)

/-- The inverse function: from a range to the tablets. -/
def tabletsOf (r : Nat) : Tablets := ⟨(r - 1) / 8 % 2 == 1, (r - 1) / 4 % 2 == 1, (r - 1) / 2 % 2 == 1, (r - 1) % 2 == 1⟩
def unread (place : Nat) (r : Nat) : Tablets := turn place (tabletsOf r)

/-! ## Properties of the reading: total, single-valued, bijective, uniform -/

theorem all_complete (t : Tablets) : t ∈ Tablets.all := by
  rcases t with ⟨_ | _, _ | _, _ | _, _ | _⟩ <;> decide

theorem all_nodup : Tablets.all.Nodup := by decide

/-- The reading of each configuration at each place is a range from 1 to 16. -/
theorem read_bounds (place : Nat) (t : Tablets) : 1 ≤ read place t ∧ read place t ≤ 16 := by
  unfold read turn; split <;> rcases t with ⟨_ | _, _ | _, _ | _, _ | _⟩ <;> decide

/-- The reading depends on the place only through its parity. -/
theorem read_parity (place : Nat) (t : Tablets) : read place t = read (place % 2) t := by
  unfold read turn; simp

/-- Each configuration has exactly one range. -/
theorem one_answer (place : Nat) (t : Tablets) : ∃ r, read place t = r ∧ ∀ r', read place t = r' → r' = r :=
  ⟨_, rfl, fun _ h => h.symm⟩

/-- The inverse function recovers the configuration from its range. -/
theorem unread_read (place : Nat) (t : Tablets) : unread place (read place t) = t := by
  unfold unread read turn; split <;> rcases t with ⟨_ | _, _ | _, _ | _, _ | _⟩ <;> rfl

/-- Different configurations have different ranges. -/
theorem read_injective (place : Nat) (t u : Tablets) (h : read place t = read place u) : t = u := by
  rw [← unread_read place t, h, unread_read]

/-- Each range is the reading of a configuration. -/
theorem read_unread (place r : Nat) (h1 : 1 ≤ r) (h2 : r ≤ 16) : read place (unread place r) = r := by
  have key : ∀ r : Fin 17, 1 ≤ r.val → read 0 (unread 0 r.val) = r.val ∧ read 1 (unread 1 r.val) = r.val := by decide
  have k := key ⟨r, by omega⟩ h1
  have e : unread place r = unread (place % 2) r := by unfold unread turn; simp
  rw [read_parity, e]
  rcases Nat.mod_two_eq_zero_or_one place with p | p <;> rw [p]
  · exact k.1
  · exact k.2

/-- Each range is the reading of exactly one configuration. A uniform distribution of configurations therefore gives a uniform distribution of ranges. -/
theorem fair (place r : Nat) (h1 : 1 ≤ r) (h2 : r ≤ 16) : (Tablets.all.filter fun t => read place t == r).length = 1 := by
  have key : ∀ r : Fin 17, 1 ≤ r.val → (Tablets.all.filter fun t => read 0 t == r.val).length = 1 ∧ (Tablets.all.filter fun t => read 1 t == r.val).length = 1 := by decide
  have k := key ⟨r, by omega⟩ h1
  have e : (fun t => read place t == r) = fun t => read (place % 2) t == r := by funext t; rw [read_parity]
  rw [e]
  rcases Nat.mod_two_eq_zero_or_one place with p | p <;> rw [p]
  · exact k.1
  · exact k.2

/-! ## The ranges

A question has fifteen cuts, `c₁ < c₂ < … < c₁₅`, written as integers in units of the last printed decimal.
Range 1 contains the numbers up to and including `c₁`; range `r` the numbers above `c₍ᵣ₋₁₎` up to and including `cᵣ`; range 16 the numbers above `c₁₅`. -/

/-- `x` lies in range `r` of the cuts `cs`. -/
def InRange (cs : List Int) (r : Nat) (x : Int) : Prop :=
  1 ≤ r ∧ r ≤ cs.length + 1 ∧ (∀ c, cs[r - 2]? = some c → 2 ≤ r → c < x) ∧ (∀ c, cs[r - 1]? = some c → x ≤ c)

/-- The range of a number: 1 plus the number of cuts below it. -/
def rangeOf (cs : List Int) (x : Int) : Nat := 1 + (cs.filter fun c => decide (c < x)).length

/-- The cuts are strictly increasing. -/
abbrev Rising (cs : List Int) : Prop := cs.Pairwise (· < ·)

theorem rangeOf_bounds (cs : List Int) (x : Int) : 1 ≤ rangeOf cs x ∧ rangeOf cs x ≤ cs.length + 1 := by
  have := List.length_filter_le (fun c => decide (c < x)) cs
  unfold rangeOf; omega

/-- In strictly increasing cuts, the cuts below `x` form an initial segment. -/
theorem below_iff (cs : List Int) (h : Rising cs) (x : Int) :
    ∀ (i : Nat) (c : Int), cs[i]? = some c → (c < x ↔ i < (cs.filter fun c => decide (c < x)).length) := by
  induction cs with
  | nil => intro i c hc; simp at hc
  | cons a as ih =>
    rw [Rising, List.pairwise_cons] at h
    intro i c hc
    by_cases ha : a < x
    · cases i with
      | zero => simp at hc; subst hc; simp [ha]
      | succ j => simp at hc; have := ih h.2 j c (by simpa using hc); simp [ha]; simpa using this
    · have none : as.filter (fun c => decide (c < x)) = [] := by
        rw [List.filter_eq_nil_iff]; intro b hb; have := h.1 b hb; simp; omega
      cases i with
      | zero => simp at hc; subst hc; simp [ha, none]
      | succ j =>
        simp at hc
        have m : c ∈ as := List.mem_of_getElem? hc
        have := h.1 c m
        simp [ha, none]; omega

/-- Every number lies in the range given by `rangeOf`. -/
theorem covered (cs : List Int) (h : Rising cs) (x : Int) : InRange cs (rangeOf cs x) x := by
  have b := rangeOf_bounds cs x
  refine ⟨b.1, b.2, ?_, ?_⟩
  · intro c hc h2
    have := (below_iff cs h x _ c hc).2 (by unfold rangeOf at *; omega)
    exact this
  · intro c hc
    have := below_iff cs h x _ c hc
    have n : ¬ c < x := by rw [this]; unfold rangeOf; omega
    omega

/-- No number lies in two different ranges. -/
theorem no_overlap (cs : List Int) (h : Rising cs) (x : Int) (r : Nat) (hr : InRange cs r x) : r = rangeOf cs x := by
  obtain ⟨h1, h2, lo, hi⟩ := hr
  have b := rangeOf_bounds cs x
  have up : r ≤ rangeOf cs x := by
    by_cases two : 2 ≤ r
    · have lt : r - 2 < cs.length := by omega
      have g : cs[r - 2]? = some cs[r - 2] := List.getElem?_eq_getElem lt
      have := (below_iff cs h x _ _ g).1 (lo _ g two)
      unfold rangeOf; omega
    · omega
  have down : rangeOf cs x ≤ r := by
    by_cases last : r - 1 < cs.length
    · have g : cs[r - 1]? = some cs[r - 1] := List.getElem?_eq_getElem last
      have := below_iff cs h x _ _ g
      have n := hi _ g
      have : ¬ (r - 1 < (cs.filter fun c => decide (c < x)).length) := by rw [← this]; omega
      unfold rangeOf; omega
    · omega
  omega

/-- Each number lies in exactly one range. -/
theorem exactly_one_range (cs : List Int) (h : Rising cs) (x : Int) : ∃ r, InRange cs r x ∧ ∀ r', InRange cs r' x → r' = r :=
  ⟨rangeOf cs x, covered cs h x, no_overlap cs h x⟩

/-! ## The distance

The score is the number of ranges between the reading and the observation. That is the ranked probability score of Epstein (1969)
for a forecast that puts everything on one range. -/

def distance (r t : Nat) : Nat := if r ≤ t then t - r else r - t

/-- The ranked probability score of the forecast "range `r`" when range `t` is observed, over sixteen ordered ranges. -/
def rps (r t : Nat) : Int :=
  ((List.range 16).map fun i => (((if r ≤ i + 1 then (1 : Int) else 0) - (if t ≤ i + 1 then 1 else 0)) ^ 2)).foldl (· + ·) 0

theorem distance_is_rps : ∀ r t : Fin 16, rps (r.val + 1) (t.val + 1) = (distance (r.val + 1) (t.val + 1) : Int) := by decide

/-- The distance is zero if and only if the ranges are equal. -/
theorem distance_zero (r t : Nat) : distance r t = 0 ↔ r = t := by unfold distance; split <;> omega

/-! ## Quarters of nearness, for the sequential test

The sixteen ranges are ordered by their distance from the observed range; of two at equal distance the lower comes first. Each quarter of that order
holds four ranges, whatever happened. So for a fair throw each quarter has a chance of exactly 1 in 4. -/

def rank (r t : Nat) : Nat :=
  ((List.range 16).filter fun i => decide (distance (i + 1) t < distance r t) || (decide (distance (i + 1) t = distance r t) && decide (i + 1 < r))).length

/-- 0 is the nearest quarter, 3 the farthest. -/
def quarter (r t : Nat) : Nat := rank r t / 4

theorem quarters_are_fair : ∀ t : Fin 16, ∀ k : Fin 4, ((List.range 16).filter fun i => quarter (i + 1) (t.val + 1) == k.val).length = 4 := by decide

/-! ## Questions with the answer yes or no

Range `r` states the probability `(2 r - 1) / 32` of the answer yes: the middle of the r-th of sixteen equal parts of the range from 0 to 1. -/

def numerator (r : Nat) : Nat := 2 * r - 1

/-- Each probability lies strictly between 0 and 1. -/
theorem probability_in_range : ∀ r : Fin 16, 0 < numerator (r.val + 1) ∧ numerator (r.val + 1) < 32 := by decide

/-- The sixteen probabilities differ and increase with the range. -/
theorem probability_rises : ∀ r s : Fin 16, r < s → numerator (r.val + 1) < numerator (s.val + 1) := by decide

/-- The mean of the sixteen probabilities is 1/2: their numerators add up to 16 times 16. -/
theorem probability_mean : ((List.range 16).map fun i => numerator (i + 1)).foldl (· + ·) 0 = 16 * 16 := by decide

/-- The square of the distance between the stated probability and the answer `x`, 0 or 1, in units of 1/1024: the Brier score of the statement. -/
def brier (r x : Nat) : Nat := let a := numerator r; let b := 32 * x; (if a ≤ b then b - a else a - b) ^ 2

/-- With sixteen equally likely ranges the expected Brier score is 341/1024, whichever of the two answers is true: the sixteen scores add up to 16 times 341. -/
theorem brier_mean : ∀ x : Fin 2, ((List.range 16).map fun i => brier (i + 1) x.val).foldl (· + ·) 0 = 16 * 341 := by decide

/-! ## The names and the sentence -/

structure Question where
  id : Nat
  text : String
  /-- text after the number -/
  after : String
  /-- number of decimals of the cuts -/
  decimals : Nat
  cuts : List Int

private def commas (s : String) : String :=
  let cs := s.toList.reverse
  let rec go : List Char → List Char
    | a :: b :: c :: d :: rest => a :: b :: c :: ',' :: go (d :: rest)
    | short => short
  String.ofList (go cs).reverse

/-- The printed form of a number: `show 2 123456` is `1,234.56`. -/
def showNumber (decimals : Nat) (x : Int) : String :=
  let n := x.natAbs; let p := 10 ^ decimals
  let whole := commas (toString (n / p)); let part := toString (n % p)
  (if x < 0 then "-" else "") ++ whole ++ (if decimals = 0 then "" else "." ++ String.ofList (List.replicate (decimals - part.length) '0') ++ part)

def rangeInWords (q : Question) (r : Nat) : String :=
  let v := fun i => showNumber q.decimals (q.cuts.getD i 0)
  if r ≤ 1 then v 0 ++ q.after ++ " or less"
  else if r ≥ 16 then "More than " ++ v 14 ++ q.after
  else "More than " ++ v (r - 2) ++ ", up to " ++ v (r - 1) ++ q.after

end Hakata
