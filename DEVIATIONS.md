# Departures from the protocol, and additions to it

`RULES.md` does not change after its publication. Every departure from it is entered here on the day on which it is noticed, whether or not it affects the result. Entries are numbered and never removed; a correction is a new entry. The ledger records each state of this file.

## Departures

None so far.

| No. | Date | Section of RULES.md | What the protocol states | What was done | Reason | Effect on the two tests | Commit |
|---|---|---|---|---|---|---|---|

## Additions

Analyses and records that the protocol does not mention. None has a part in the decision on H0.

| No. | Date | What | Files |
|---|---|---|---|
| A1 | 1 January 2027 | Record of the device: all shots in order, calibration, times, tests for drift and dependence | `code/device.py`, `locked/device.json`, `locked/device_time.json` |
| A2 | 1 January 2027 | Result of the examination named in section 10, point 9, whatever it is | `results/envelope_check.txt` |
| A3 | 1 January 2027 | Two reporting guidelines answered item by item, with what the protocol does not state | `REPORTING.md` |
| A4 | 1 January 2027 | A version on the first day of each month in which a file has changed, as a release that Zenodo archives; the number and the text are written by a program | `code/archive.py`, `.github/workflows/archive.yml`, `ledger/versions.csv` |
| A5 | 2 January 2027 | Delimitations of the study in sixteen numbered and dated notes, written after the throw and before the first observation, and a list of seventeen precedents | `delimitations/notes.md`, `delimitations/precedents.md` |

## Repairs

Repairs of `code/collect.py` under section 5, point 7.

| No. | Date | Source | Fault | Repair | Questions concerned | Commit |
|---|---|---|---|---|---|---|
