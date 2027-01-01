"""The intervals. Fifteen increasing cuts define sixteen intervals; a value equal to a cut belongs to the lower interval. The cuts are computed by cuts.py."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
def band_of_value(v, cuts):
    return 1 + sum(v > c for c in cuts)
def band_of_fall(S, K, C, N):
    """Interval of a configuration. 1 denotes the marked side up."""
    return 8 * S + 4 * K + 2 * C + N + 1
