#!/bin/sh
# Commits and pushes the files that a step has produced.   sh code/save.sh "Name of the step"
cd "$(dirname "$0")/.." && git config user.name 'github-actions[bot]' && git config user.email '41898282+github-actions[bot]@users.noreply.github.com' && git add locked results ledger 2>/dev/null
[ -d ledger ] && git add ledger; [ -d results ] && git add results; git add locked
git diff --cached --quiet && exit 0
git commit -qm "$1" && for i in 1 2 3; do git pull -q --rebase origin main && git push -q origin HEAD:main && exit 0; sleep 5; done; exit 1
