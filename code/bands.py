"""Computation of the cuts. Fifteen cuts define sixteen intervals; a value equal to a cut belongs to the lower interval.
All cuts are computed by this file from past values."""
import math, os, statistics as st
from statistics import NormalDist
HERE = os.path.dirname(os.path.abspath(__file__))
Z = [NormalDist().inv_cdf(i / 16) for i in range(1, 16)]
NAMES = ["Mashangula","Ntakwala","Lumwe","Mitengwe","Kwami","Mbango","Take","Kwaga","Chilume",
         "Mpululu","Zvibili","Ntagwana","Mbizimbili","Ku-lela","Vuba","Mbunga"]
F = {"log": (math.log, math.exp), "id": (float, float), "sqrt": (math.sqrt, lambda x: max(x, 0) ** 2)}

def band_of_value(v, cuts):
    return 1 + sum(v > c for c in cuts)

def band_of_fall(S, K, C, N):
    """Interval of a configuration. 1 denotes the marked side up."""
    return 8 * S + 4 * K + 2 * C + N + 1

def round_strict(cuts, dec):
    """Rounds the cuts and separates equal neighbours, from the middle outwards, so that the sequence is strictly increasing."""
    step = 10 ** -dec; k = [round(c / step) for c in cuts]
    for i in range(8, 15): k[i] = max(k[i], k[i - 1] + 1)
    for i in range(6, -1, -1): k[i] = min(k[i], k[i + 1] - 1)
    return [round(x * step, dec) if dec > 0 else x * 10 ** -dec for x in k]

def normal_cuts(centre, sd, dec, tr="id"):
    inv = F[tr][1]
    return round_strict([inv(centre + z * sd) for z in Z], dec)

def centre_spread(h, t, method, tr="log", n=24, k=1, cutoff=None):
    """h: {month index: value}; t: target month. Only months up to cutoff are used."""
    f = F[tr][0]
    d = {a: f(v) for a, v in h.items() if cutoff is None or a <= cutoff}
    last = max(d); hor = t - last
    if method == "walk":      # last value; spread from all past changes over the same interval of time
        c = st.mean(d[a] for a in sorted(d)[-k:])
        ch = [d[a + hor] - d[a] for a in d if a + hor in d]
        return c, math.sqrt(st.mean(x * x for x in ch))
    if method == "change":    # last value plus the mean change between the same two calendar months
        ch = [d[a + hor] - d[a] for a in d if a + hor in d and (last - a) % 12 == 0][-n:]
        return d[last] + st.mean(ch), st.stdev(ch)
    if method == "yoy":       # same month one year earlier plus the median yearly change
        g = [d[a] - d[a - 12] for a in sorted(d) if a - 12 in d][-n:]
        b, s = t - 12, 1
        while b not in d: b -= 12; s += 1
        return d[b] + s * st.median(g), st.stdev(g) * math.sqrt(s)
    if method == "level":     # the same month in the last n years
        v = [d[a] for a in sorted(d) if (a - t) % 12 == 0][-n:]
        return st.mean(v), st.stdev(v)
    if method == "pool":      # the last n months
        v = [d[a] for a in sorted(d)][-n:]
        return st.mean(v), st.stdev(v)
    raise ValueError(method)

def cuts_for(h, t, dec, method, tr="log", n=24, k=1, cutoff=None):
    c, s = centre_spread(h, t, method, tr, n, k, cutoff)
    return normal_cuts(c, s, dec, tr)
