# Two reporting guidelines, answered item by item

The protocol was published before this file and does not change. This file states where each item of two guidelines is answered, and which items are not answered. An item that is missing in the protocol is called missing here, even where an explanation follows.

- **EPIFORGE 2020**, for studies of forecasts: Pollett S and others (2021), *Recommended reporting items for epidemic forecasting and prediction research*, [PLoS Medicine 18(10): e1003793](https://pmc.ncbi.nlm.nih.gov/articles/PMC8525759). Written for epidemics; items 18 and 19 apply to these only.
- **SPIRIT 2025**, for protocols of randomised trials: Chan A-W and others (2025), [BMJ 389: e081477](https://discovery.ucl.ac.uk/10207932/1/SPIRIT%202025%20BMJ.pdf). Written for trials with people. This study has none: its units are questions. The guideline is used because its items on randomisation, concealment and analysis fit every randomised experiment.

"R" is `RULES.md` with the number of the section.

## Summary

Missing, or present only in part:

1. **Length of the horizon** (EPIFORGE 13). The dates are given, the reason for them is not. They are the dates of the question bank. For the 2,398 candidates on numbers the time from 1 January 2027 to the date is 14 to 353 days, with a median of 126; for the questions with the answer yes or no, 14 to 452 days to the closing date, with a median of 90. The protocol contains no analysis by length of horizon.
2. **Number of the version** (EPIFORGE 16, SPIRIT 2). The protocol has a date and a SHA-256 value, but no number of a version.
3. **Funding, competing interests, tasks of each contributor** (SPIRIT 3a to 3c, 7a, 7b). Not reported.
4. **Ethics** (SPIRIT 30). The protocol does not say that no committee was asked. None was: no person takes part and no data on persons are collected. Some questions of platforms concern public persons.
5. **Involvement of those concerned** (SPIRIT 11). No diviner took part in the design. The names and meanings come from printed sources.
6. **Monitoring by others** (SPIRIT 28a, 29). No independent committee or auditor is named. The record in `ledger/` is public and can be checked by anyone; that is not the same as a person whose task it is to check.
7. **Plan of publication** (SPIRIT 8). The results are published in this repository. No other place is promised.

## EPIFORGE 2020

| Item | What is asked | Answer | State |
|---|---|---|---|
| 1 | Forecast or prediction named in title or abstract | R, abstract: outcomes tested as information about future events | Yes |
| 2 | Purpose and targets | R abstract, 2, 3.2 | Yes |
| 3 | Methods fully documented | R 3 to 7; every step is a program in `code/` | Yes |
| 4 | Prospective, in real time or retrospective | R "Field": prospective | Yes |
| 5 | Origin of the input data | R 3.1, 3.3; `bank/cuts.json` with address, time and SHA-256 value. The forecasts themselves use no data: they come from a measurement | Yes |
| 6 | Source data, or the reason for their absence | `bank/`; past values of series are not copied, apart from the last; answers of FRED are not stored, because its terms do not allow copies (R 3.3, 5) | Yes |
| 7 | Processing of the data | R 3.2, 3.3, 5 | Yes |
| 8 | Type of model and its assumptions | R 1 (reading), 3.3 (normal changes for the cuts), 4. The forecast is a random outcome read by a fixed function; no model of the events exists | Yes |
| 9 | Code | `code/`, AGPL-3.0 | Yes |
| 10 | Validation of the model, with reasons | The function is proved in Lean 4 (R 9); the analysis is tested on simulated years (`code/test_all.py`). No validation on past events was made: the test is the study | In part |
| 11 | Evaluation of accuracy, with reasons | R 6, 7 | Yes |
| 12 | Comparison with another method, with reasons | R 4.5 (control arm), 7.4 (estimates of the crowd), 7.7 f (constant forecast) | Yes |
| 13 | Horizon and the reason for its length | Dates in `bank/candidates.csv` and `bank/yesno.csv`; no reason in the protocol | **In part** |
| 14 | Uncertainty of the forecasts | First test: a reading names one interval and states no uncertainty; that is the design. Second test: each reading is a probability | Yes |
| 15 | Summary in plain words | First paragraphs of `README.md` | Yes |
| 16 | Version with a time stamp | Time stamps in `ledger/`; no number of a version | **In part** |
| 17 | Weaknesses | R 10 | Yes |
| 18 | Consequences for public health | Does not apply | - |
| 19 | Validity for other populations | Does not apply; for other questions, years and devices see R 10.10 | - |

## SPIRIT 2025

| Item | What is asked | Answer | State |
|---|---|---|---|
| 1a | Title with the design | R: "study protocol"; `README.md` and `CITATION.cff`: "a prospective randomised test" | Yes |
| 1b | Structured summary | R, abstract | In part: not structured |
| 2 | Version of the protocol | Date and SHA-256 value; no number | **In part** |
| 3a | Names, affiliations and tasks | `CITATION.cff`: one author; tasks not stated | **In part** |
| 3b, 3c | Sponsor and its part | Not stated. IBM, NIST, drand, the question bank and the platforms have no part in the study; `README.md` says so for the bank and the sources of data | **Missing** |
| 3d | Committees | None; not stated | **Missing** |
| 4 | Registration | The study is in no registry | No |
| 5 | Access to protocol and plan of analysis | Public, in this repository | Yes |
| 6 | Sharing of data and code | Public; exceptions in R 5 | Yes |
| 7a | Funding | Not reported | **Missing** |
| 7b | Competing interests | Not reported | **Missing** |
| 8 | Plan of publication | Results in this repository (R 7.6) | In part |
| 9a | Background and reason | `README.md` "Why hakata"; earlier tests of oracles are on the site, not in the protocol | In part |
| 9b | Reason for the comparison | R 4.5, 7.4 | In part: described, with little reason |
| 10 | Objectives | R 2 | Yes |
| 11 | Involvement of those concerned | None; not stated | **Missing** |
| 12 | Design | R 4: one reading for each question, second arm of the same questions, framework superiority to chance | Yes |
| 13 | Setting | R 3.1, 3.4 | Yes |
| 14a | Criteria of selection | R 3.2, 3.3 | Yes |
| 14b | Criteria for those who apply the intervention | Does not apply: a program does | - |
| 15a | Intervention and comparison | R 4.3, 4.5 | Yes |
| 15b | Rules for stopping or changing | R 4.3 (job without a result), 7.6 (no stop for an interim result) | Yes |
| 15c, 15d | Adherence, other care | Does not apply | - |
| 16 | Outcome measures | R 6 | Yes |
| 17 | Harms | No person takes part. The rules remove questions on accusations and deaths (R 3.2) | Yes |
| 18 | Schedule | R 4, 5: order, throw, daily reading, last day 30 April 2028 | Yes |
| 19 | Size of the sample | R 8 | Yes |
| 20 | Recruitment | Does not apply: questions are taken by program | - |
| 21a, 21b | Sequence of randomisation | R 4.2: two public random numbers; no strata, at most two questions for each series | Yes |
| 22 | Concealment | R 4.2: the order does not exist when the files become public. The falls do not exist when the order becomes public | Yes |
| 23 | Who carries it out | R 4.2, 4.3: programs, started without a person | Yes |
| 24a to 24c | Blinding | R 5: the program that reads the values does not open the falls; the two readers get a sheet without falls; the falls are public (R 10.8) | In part: possible to break |
| 25a | Collection of data | R 5 | Yes |
| 25b | Completeness | R 5.4, 5.6 | Yes |
| 26 | Management of data | R 5, 11 | Yes |
| 27a | Analysis of the outcomes | R 7.1 to 7.3 | Yes |
| 27b | Who is analysed | R 5.5, 5.6, 7.6 | Yes |
| 27c | Missing data | R 5.6, 7.8 a | Yes |
| 27d | Further analyses | R 7.7, 7.8, 7.10 | Yes |
| 28a | Committee for monitoring | None; not stated | **Missing** |
| 28b | Interim analyses | R 7.6: written daily, never final, stop nothing | Yes |
| 29 | Monitoring of the conduct | R 11: public ledger; no person named | In part |
| 30 | Approval by an ethics committee | Not stated; none was asked | **Missing** |
| 31 | Changes of the protocol | R "Status": none. Departures are entered in `DEVIATIONS.md` | Yes |
| 32a, 32b | Consent | Does not apply | - |
| 33 | Confidentiality | Does not apply: no data on participants | - |
| 34 | Care after the trial | Does not apply | - |
