"""Aligning what was expected with what was heard.

The core problem: the expected word has N phonemes, the model heard M, and N
and M are often different (a sound got dropped, or an extra vowel crept in).
We need to decide which heard sound corresponds to which expected sound before
we can say what went wrong.

This is the classic *edit distance* problem, solved with dynamic programming
(Needleman-Wunsch / weighted Levenshtein). The twist is the substitution cost:
instead of "different = 1", we use how far apart two sounds are in
articulatory features. Mistaking θ for t (one feature apart) is cheap; θ for
m is expensive. That makes the alignment line up sounds the way a phonetician
would.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from functools import lru_cache
import warnings

from .ipa import is_accent_variant

with warnings.catch_warnings():
    warnings.simplefilter("ignore", SyntaxWarning)  # panphon has old regex strings
    import panphon

_FT = panphon.FeatureTable()

INDEL_COST = 0.6  # cost of a missing or extra sound
ACCENT_VARIANT_COST = 0.1


@lru_cache(maxsize=4096)
def _features(unit: str) -> tuple[tuple[int, ...], tuple[int, ...]] | None:
    """Feature vectors of the first and last segment of a unit.

    For a plain sound both are the same. For a diphthong like ``aɪ`` we keep
    the start and end points, since that glide is what makes it a diphthong.
    """
    segs = _FT.word_fts(unit)
    if not segs:
        return None
    return tuple(segs[0].numeric()), tuple(segs[-1].numeric())


def _hamming(a: tuple[int, ...], b: tuple[int, ...]) -> float:
    # Features are -1/0/+1, so a full disagreement contributes 2.
    return sum(abs(x - y) for x, y in zip(a, b)) / (2 * len(a))


@lru_cache(maxsize=16384)
def feature_distance(a: str, b: str) -> float:
    """0.0 (identical) .. 1.0 (very different) articulatory distance."""
    if a == b:
        return 0.0
    fa, fb = _features(a), _features(b)
    if fa is None or fb is None:
        return 1.0
    d = (_hamming(fa[0], fb[0]) + _hamming(fa[1], fb[1])) / 2
    # Typical one-feature differences are ~0.05; unrelated sounds are ~0.35+.
    return min(1.0, d / 0.4)


def substitution_cost(expected: str, heard: str) -> float:
    if expected == heard:
        return 0.0
    if is_accent_variant(expected, heard):
        return ACCENT_VARIANT_COST
    # A real substitution always costs something (0.3) plus how different it
    # is. Two indels cost 1.2, so the aligner prefers pairing sounds up.
    return 0.3 + 0.7 * feature_distance(expected, heard)


@dataclass
class AlignedPair:
    expected: str | None  # None = extra sound the speaker added
    heard: str | None  # None = expected sound the speaker skipped
    status: str  # "match" | "accent" | "substitution" | "missing" | "extra"
    cost: float

    def to_dict(self) -> dict:
        return asdict(self)


def align(expected: list[str], heard: list[str]) -> tuple[list[AlignedPair], float]:
    """Optimal alignment of two unit sequences. Returns (pairs, total cost)."""
    n, m = len(expected), len(heard)
    # dp[i][j] = cheapest way to turn expected[:i] into heard[:j]
    dp = [[0.0] * (m + 1) for _ in range(n + 1)]
    back = [[""] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        dp[i][0], back[i][0] = i * INDEL_COST, "del"
    for j in range(1, m + 1):
        dp[0][j], back[0][j] = j * INDEL_COST, "ins"

    for i in range(1, n + 1):
        for j in range(1, m + 1):
            options = [
                (dp[i - 1][j - 1] + substitution_cost(expected[i - 1], heard[j - 1]), "sub"),
                (dp[i - 1][j] + INDEL_COST, "del"),
                (dp[i][j - 1] + INDEL_COST, "ins"),
            ]
            dp[i][j], back[i][j] = min(options)

    # Walk the back-pointers from the bottom-right corner to recover the path.
    pairs: list[AlignedPair] = []
    i, j = n, m
    while i > 0 or j > 0:
        move = back[i][j]
        if move == "sub":
            e, h = expected[i - 1], heard[j - 1]
            cost = substitution_cost(e, h)
            status = "match" if e == h else "accent" if is_accent_variant(e, h) else "substitution"
            pairs.append(AlignedPair(e, h, status, round(cost, 3)))
            i, j = i - 1, j - 1
        elif move == "del":
            pairs.append(AlignedPair(expected[i - 1], None, "missing", INDEL_COST))
            i -= 1
        else:
            pairs.append(AlignedPair(None, heard[j - 1], "extra", INDEL_COST))
            j -= 1
    pairs.reverse()
    return pairs, dp[n][m]
