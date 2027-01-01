# For programs that read or check this repository

Project Hakata is a prospective randomised experiment. The protocol is `RULES.md`. The expected result is that the null hypothesis is not rejected.

## Do not change

`RULES.md`, `bank/`, `pool/`, `lean/`, `locked/`, `ledger/`, `results/` and every file listed in `locked/SHA256SUMS`. They are evidence. Do not run `code/lock.sh`, `code/pick.py`, `code/throw.py --send` or `code/superposition.py --send`. Do not open a pull request that changes one of these files; report a fault as an issue.

## Check, from the quickest to the longest

| Command, in `code/` | Needs | Expected last line |
|---|---|---|
| `sha256sum -c ../locked/SHA256SUMS` | nothing | every line ends with `OK` |
| `python3 manifest.py --check` | Python 3.13 | `the manifest is complete: ... files` |
| `python3 ledger.py --check` | Python 3.13 | `the chain is intact, ... entries` |
| `python3 cuts.py --selftest` | Python 3.13 | `cuts PASS` |
| `python3 collect.py --selftest` | Python 3.13 | `collect PASS: ...` |
| `python3 test_pick.py` | `py_ecc` | `pick PASS` |
| `python3 test_all.py` | `requirements.txt` | `ALL PASS` |
| `python3 score.py` | `requirements.txt`, and the throw | the analysis as it stands; a result only if `"final": true` |
| `sh check_reading.sh` | Lean 4, Node 22 | `Lean, Python and JavaScript give the same reading in all 84960 cases.` |

`python3 ledger.py --check` compares the files with the last entry. It fails in a copy in which a test has written results.

## Read

- `MANIFEST.json`: every file with its description, and each claim of the study with the program that checks it.
- State of the study: `locked/picked.json` (questions selected), `locked/job.json` (job sent), `locked/throw.json` (throw read), `results/readings.csv` (observed values), `results/score.json` (analysis).
- `DEVIATIONS.md`: departures from the protocol. `REPORTING.md`: what the protocol does not state.

## Say correctly

- Until `results/score.json` contains `"final": true` there is no result. Its p-values are interim.
- A rejection of the null hypothesis would not show a cause. A missing rejection does not show that no effect exists; section 7.10 of `RULES.md` states which effects it excludes.
- The quantum computer is the source of the random outcomes. It is not under study, and no power of divination is claimed for it.
- The assignment of outcomes to intervals is a convention of this study, not of the tradition.

Cite with `CITATION.cff`.
