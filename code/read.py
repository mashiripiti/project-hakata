"""The reading function in Python. The reference is lean/Reading.lean; both print the same line for each configuration of each candidate.
  python3 read.py table                      all readings of all candidates
  python3 read.py picked.json throw.json     the readings of one execution"""
import csv, json, sys
from bands import HERE, band_of_fall
FALLS = {int(r["range"]): (r["name"], r["meaning"]) for r in csv.DictReader(open(HERE + "/../pool/falls.csv"))}
CANDIDATES = json.load(open(HERE + "/../bank/candidates.json")); YESNO = json.load(open(HERE + "/../bank/binary.json"))
def answer(q, r):
    v = lambda i: f"{q['cuts'][i]:,.{q['decimals']}f}"; w = q["words"]
    return f"{v(0)}{w} or less" if r == 1 else f"More than {v(14)}{w}" if r == 16 else f"More than {v(r-2)}, up to {v(r-1)}{w}"
def probability(r):
    """The probability of the answer yes that interval r states: the middle of the r-th of sixteen equal parts of the range from 0 to 1."""
    return (2 * r - 1) / 32
def fall(place, raw):
    """At even places all four bits are inverted, so that a constant bias of the device has opposite effects at odd and even places."""
    return [int(b) if place % 2 else 1 - int(b) for b in raw]
def line(name, text, answers, place, raw):
    r = band_of_fall(*fall(place, raw)); n, m = FALLS[r]
    return f"{place}\t{name}\t{raw}\t{r}\t{text}: {answers(r)}. The fall is {n} ({m})."
def number(q, place, raw): return line(q["id"], q["question"], lambda r: answer(q, r), place, raw)
def yesno(i, place, raw): return line(f"Y{i}", YESNO[i - 1]["question"], lambda r: f"yes with probability {2 * r - 1}/32", place, raw)
if __name__ == "__main__":
    if sys.argv[1:] == ["table"]:
        for place in (1, 2):
            for b in range(16):
                raw = f"{b:04b}"
                for q in CANDIDATES: print(number(q, place, raw))
                for i in range(1, len(YESNO) + 1): print(yesno(i, place, raw))
    else:
        by = {q["id"]: q for q in CANDIDATES}; p = json.load(open(sys.argv[1])); shots = json.load(open(sys.argv[2]))["falls"]; n = len(p["numbers"]); assert n == 300 and len(p["yesno"]) == len(YESNO) and len(shots) == n + len(YESNO)
        for i, (q, f) in enumerate(zip(p["numbers"] + p["yesno"], shots), 1): print(number(by[q], i, f["measured"]) if i <= n else yesno(q, i, f["measured"]))
