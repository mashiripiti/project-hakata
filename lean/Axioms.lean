import Hakata
import Falls
import Questions
/-! Prints the axioms on which each theorem depends. Lean's own three axioms are allowed (`propext`, `Classical.choice`, `Quot.sound`);
`sorryAx` (an incomplete proof) and `ofReduceBool` (reliance on the compiler) are not, and the check fails if either appears. -/
open Hakata
#print axioms read_bounds
#print axioms unread_read
#print axioms read_injective
#print axioms read_unread
#print axioms fair
#print axioms exactly_one_range
#print axioms distance_is_rps
#print axioms distance_zero
#print axioms table_is_the_sum
#print axioms table_is_complete
#print axioms all_rise
#print axioms number_of_questions
#print axioms quarters_are_fair
#print axioms probability_in_range
#print axioms probability_rises
#print axioms probability_mean
#print axioms brier_mean
