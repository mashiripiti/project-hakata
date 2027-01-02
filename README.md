# Project Hakata

[![Proof and checks](https://github.com/mashiripiti/project-hakata/actions/workflows/checks.yml/badge.svg)](https://github.com/mashiripiti/project-hakata/actions/workflows/checks.yml)
[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mashiripiti/project-hakata/blob/main/notebooks/Hakata.ipynb)

**A method for fixing predictions in public before the outcome, with public evidence that they were not changed afterwards. It consists of free tools that anyone can copy, and it is applied here to a divination system.**

The questions come from a public question bank and not from the authors. 2,398 candidates about published numbers of 2027, and 257 questions of prediction platforms with the answer yes or no, are fixed in this repository with their sources, dates and rules. A public random number that did not exist at that time selects 300 of the candidates and puts all questions in order. A quantum computer then selects one of sixteen statements for each question, without knowledge of the question. In the course of 2027 programs read the true values. The analysis, fixed in advance, states whether the selected statements were nearer to the truth than chance allows. The expected result is that they were not.

- **Question of the study.** Do the outcomes of a four-tablet divination system (*hakata*) contain information on future events?
- **Null hypothesis.** They do not: outcome and event are independent.
- **First test.** 300 questions on numbers, sixteen intervals each. The probability of a correct interval by chance is 1/16. With 300 observations the null hypothesis is rejected at 32 correct intervals or more, where chance gives 18.75, or at a mean distance so small that chance gives it with a probability of at most 0.0025. This second line is computed from the observations: about 4.73, where chance gives 5.31, if they are spread evenly over the intervals, and lower if they lie near the middle.
- **Second test.** 257 questions with the answer yes or no. Each outcome states a probability from 1/32 to 31/32, and the Brier score measures its error. With 257 answers the null hypothesis is rejected at a mean score of about 0.286 or less, whatever the answers are; chance gives 0.333. The score of the estimates of three prediction platforms is reported for comparison.
- **Level.** 0.01 in total, divided in advance: 0.005 for each test.
- **Type of study.** Prospective randomised experiment, specified in public before the randomisation. At its publication it is not registered with a registry.

Text, sources and simulations: [project-hakata.pages.dev](https://project-hakata.pages.dev). Full protocol: [`RULES.md`](RULES.md).

## Why hakata

Hakata are four tablets, each marked on one side, used for divination on the Zimbabwean plateau and among its neighbours. Thrown together they have sixteen outcomes, and each outcome has a name and a recorded set of meanings. The hakata were chosen for their record (four pieces of wood cast as lots in 1561, the word by 1609, the carved set of four from 1891) and for their structure: four elements with two sides give sixteen signs in one operation, as four binary digits do. No descent of the computer from the hakata is claimed. In this study one qubit represents each tablet.

## Source of the questions

[ForecastBench](https://www.forecastbench.org) is a public benchmark of the Forecasting Research Institute for the forecasts of language models and of people. Its question sets are published in [forecastbench-datasets](https://github.com/forecastingresearch/forecastbench-datasets) (CC BY-SA 4.0) and described in Karger E and others (2025), *ForecastBench: A Dynamic Benchmark of AI Forecasting Capabilities*, ICLR 2025, [arXiv 2409.19839](https://arxiv.org/abs/2409.19839). This study uses one fixed state of them, commit [`2d5101b`](https://github.com/forecastingresearch/forecastbench-datasets/tree/2d5101b6e057b6ed9184043074c49484071db9ef).

The subjects, sources and dates are those of the bank. The sixteen intervals are computed by this study, for all series by one formula, from past values that the Federal Reserve Bank of St. Louis and the European Central Bank publish. Written rules decide which questions are left out, and `bank/left_out.csv` and `bank/excluded.csv` list each of them with its reason. ForecastBench and the named sources have no part in this study.

## How it works

| Step | What happens | What it excludes | How to check it |
|---|---|---|---|
| 1. Candidates | `code/bank.py` selects the candidates from the public question sets by written rules; `code/cuts.py` computes their intervals from past values. All are published in `bank/`, and their SHA-256 values are in `locked/SHA256SUMS` | Questions written or selected by the author; a question or a cut changed after the throw | `python3 bank.py` on the public sets gives the same files; `sha256sum -c ../locked/SHA256SUMS` in `code/` |
| 2. Selection and order | Two public random numbers that did not exist at the time of publication select the 300 questions on numbers and put all questions in order: a pulse of the [NIST randomness beacon](https://csrc.nist.gov/projects/interoperable-randomness-beacons) and the round of the [drand network](https://drand.love) five minutes later. Both signatures are checked | Selection by the author, by NIST or by the operators of drand alone | `code/pick.py`, `code/beacons.py`; both answers are in `locked/picked.json` |
| 3. Throw | Four qubits, one Hadamard gate each, are measured 4,557 times in one job on a quantum computer of IBM. Shot *i* answers the question in place *i*; 4,000 further shots test the device | Selection of the outcomes by a person | The number of the job is public before its result is requested (`locked/job.json`) |
| 4. Reading | The function R = 1 + 8S + 4K + 2C + N assigns each outcome to one of sixteen intervals; for a question with the answer yes or no, interval R states the probability (2R − 1)/32. [Lean 4](https://lean-lang.org) proves that the function is one to one and that the intervals of each candidate contain every number exactly once | Interpretation by a person or by a language model | `lean/Hakata.lean`, `code/check_reading.sh`; the same rule as a [DMN](https://www.omg.org/dmn/) table, checked by [Z3](https://github.com/Z3Prover/z3) |
| 5. Answers | Every day `code/collect.py` reads the values that are due, from the official source, and the answers that ForecastBench records. It never opens the outcomes of the throw | Favourable reading of an answer | `results/readings.csv`, with the address and the SHA-256 value of each answer as received |
| 6. Analysis | `code/score.py` applies the tests of `RULES.md` with published packages | Selection of a favourable test | `code/test_all.py` |
| 7. Record | Each step is an entry in `ledger/` that contains the SHA-256 value of every file of the protocol, the bank, the programs, the proofs and the results, and of the entry before. [OpenTimestamps](https://opentimestamps.org) commits each entry to the Bitcoin blockchain, and [GitHub](https://docs.github.com/en/actions/concepts/security/artifact-attestations) attests which program made which file | Insertion or alteration at a later time | `python3 code/ledger.py --check`; `ots verify ledger/0001.json.ots`; `gh attestation verify locked/picked.json -R mashiripiti/project-hakata` |

A control arm receives a second set of readings, computed from the same public random numbers without a quantum computer.

## Files

| Path | Content |
|---|---|
| `RULES.md` | The protocol: definitions, hypotheses, selection, procedure, analysis, power, limitations |
| `bank/candidates.csv`, `bank/candidates.json` | The 2,398 candidates on numbers: official title, series, date, unit, last value, 15 cuts, source, question set |
| `bank/yesno.csv`, `bank/binary.json` | The 257 questions with the answer yes or no: text, closing date, platform, estimate with its date |
| `bank/cuts.json` | For each series: address, time of reading, SHA-256 value of the answer, number of past values, cuts |
| `bank/left_out.csv`, `bank/excluded.csv` | Everything that the rules left out, with the reason |
| `pool/falls.csv`, `pool/hakata.dmn` | The sixteen outcomes with their names, and the reading as a decision table |
| `locked/` | SHA-256 values of the fixed files; later the selection and order, the number of the job, the throw and its reading |
| `lean/` | Definitions, theorems and the program that performs the reading |
| `code/` | All programs in Python and shell, and one in JavaScript |
| `results/` | Values read in 2027, stored answers of the sources, the analysis, the power calculation |
| `ledger/` | The record of each step with its time stamps |
| `delimitations/` | Delimitations of the study in numbered and dated notes, each with its evidence and the principal objection, and a list of precedents |
| `MANIFEST.json` | Every file with its description, size and SHA-256 value, and the claims of the study with the program that checks each of them |
| `CITATION.cff` | Citation data |

A file that is absent has not been produced yet. The states are, in this order: `locked/SHA256SUMS` (candidates fixed), `locked/picked.json` (questions selected), `locked/job.json` (job sent), `locked/throw.json` and `locked/reading.tsv` (throw read), `results/readings.csv` (answers, from January 2027), `results/score.json` (analysis; final in 2028, when `"final": true`).

## Repeat the checks

The [notebook](https://colab.research.google.com/github/mashiripiti/project-hakata/blob/main/notebooks/Hakata.ipynb) repeats the main calculations in a browser, without an account of IBM. The complete set needs Python 3.13, Node 22 and Lean 4:

```
cd code
sha256sum -c ../locked/SHA256SUMS                  # the fixed files
pip install -r requirements.txt
git clone https://github.com/forecastingresearch/forecastbench-datasets /tmp/source
git -C /tmp/source checkout 2d5101b6e057b6ed9184043074c49484071db9ef
python3 bank.py /tmp/source && python3 candidates.py && git diff --stat ../bank   # the candidates selected again: no change
sh check_reading.sh                                # Lean proves the reading; Python and JavaScript give the same 84,960 results
python3 check_table.py                             # a DMN engine and Z3 on the same table
python3 check_values.py                            # Lean and Python name the same interval for each value
python3 test_pick.py                               # the order: both beacons, one of them, none, a false signature
python3 cuts.py --selftest                         # the formula of the cuts, without the network
python3 collect.py --selftest                      # the collection of the answers, without the network
python3 test_all.py                                # the analysis on simulated years; false rejections under the null hypothesis
python3 power.py                                   # the power of both tests
python3 ledger.py --check                          # the chain of the record
```

A new reading of the past values with `cuts.py` can differ from `bank/cuts.json`, because the sources add and revise values.

## Use the method for other predictions

1. Copy the repository. Change the rules and the commit in `code/bank.py`, and in `code/cuts.py` the addresses of the sources.
2. Run `bank.py`, `cuts.py`, `candidates.py`, `build_lean.py`, `build_dmn.py`, `sh lock.sh` and `manifest.py`.
3. Put your own IBM key into the secret `IBM_QUANTUM_TOKEN` of the repository. The free plan of IBM is sufficient. It includes 600 seconds of machine time in 28 days. The throw of this study needs about 3.6 seconds by the [formula of IBM](https://quantum.cloud.ibm.com/docs/guides/estimate-job-run-time), 2 seconds and 0.00035 seconds for each of 4,557 shots, and IBM cancels the job after 120 seconds at the latest (`SECONDS` in `code/throw.py`). The time charged is stored in `locked/throw.json`.
4. Publish. The selection, the throw, the reading, the collection of the answers and the record then run without a person.

The predictions need not come from a quantum computer. To test another source of predictions, replace step 3 of the table and keep the others.

## Limitations

- A traditional consultation consists of several throws and a discussion with a diviner. One outcome for one question is a simplification, and the correspondence between outcomes and intervals is a convention of this study without basis in the tradition. A result applies to this procedure alone. One secondary analysis uses meanings that five diviners in Zimbabwe gave in print in 1950 and 1954 (`pool/hunt.csv`).
- The questions on numbers concern mostly finance and central banking in the United States and the euro area, because the question bank does. They are a selection and not a sample of all that is published.
- Many of the series move together. This does not affect the probability of a false rejection; it lowers the power.
- On Manifold the person who wrote a question decides its answer. 50 questions are of this kind.
- The series of the Federal Reserve Bank of St. Louis have one source. Those of the European Central Bank have a second one, a copy.
- The throw relies on the report of one manufacturer. A job at IBM can be opened only from the account that sent it; the public evidence is the log of the program that sent it and read it.
- Rejection of the null hypothesis would establish a deviation and not its cause. `RULES.md`, section 10, has the complete list.

## Names

The names of the sixteen outcomes are Kalanga names recorded in Francistown by [Wim van Binsbergen (1995)](https://quest-journal.net/shikanda/african_religion/techno.htm). The names of the tablets, in the order of the qubits, are Chitokwadzima, Kwami, Chirume and Nhokwara; spellings differ between sources. The two sets are paired by age and sex after the table of van Binsbergen (1996), [*Transregional and historical connections*](https://www.quest-journal.net/shikanda/african_religion/trans.htm): Chilume stands for Chitokwadzima and Lumwe for Chirume, although by the form of the word Chilume corresponds to Chirume. The names have no part in the analysis.

The names and meanings are knowledge of diviners, recorded by van Binsbergen in Francistown, Botswana; the names of the tablets are Shona.

## Citation and licence

Ansa Fungurani (2027). *Project Hakata: a prospective randomised test of a four-tablet divination system against public observations of 2027.* https://github.com/mashiripiti/project-hakata. Data for citation programs: `CITATION.cff`.

Code: GNU Affero General Public License 3.0 (`LICENSE`). Questions, rules and other texts: Creative Commons Attribution-ShareAlike 4.0 (`LICENSES/CC-BY-SA-4.0.txt`). The question sets are the work of the Forecasting Research Institute, used and changed under the same licence: selected by rule, numbered, and supplied with intervals. The names and last values of the series belong to their owners, some of them private companies, and are not covered by these licences.
