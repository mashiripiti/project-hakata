#!/bin/sh
# Lean checks all proofs and prints the readings of all configurations of all candidates. The implementations in Python and JavaScript must print the same lines.
set -e
cd "$(dirname "$0")"; T=$(mktemp -d)
python3 build_lean.py > /dev/null && git diff --exit-code ../lean
cd ../lean; export LEAN_PATH=.
for f in Hakata Falls Questions YesNo; do lean -o $f.olean $f.lean; done
lean Axioms.lean | tee "$T/axioms"
if grep -E "sorryAx|ofReduceBool|trustCompiler" "$T/axioms"; then echo "A proof is incomplete."; exit 1; fi
[ "$(grep -c "Hakata\." "$T/axioms")" = "$(grep -c "^#print" Axioms.lean)" ]
lean --run Reading.lean table > "$T/lean"
cd ../code; python3 read.py table > "$T/python"; node read.js table > "$T/js"
cmp "$T/lean" "$T/python"; cmp "$T/lean" "$T/js"; [ "$(wc -l < "$T/lean")" -eq "$(python3 -c "from read import *; print(32 * (len(CANDIDATES) + len(YESNO)))")" ]
echo "Lean, Python and JavaScript give the same reading in all $(wc -l < "$T/lean") cases."
