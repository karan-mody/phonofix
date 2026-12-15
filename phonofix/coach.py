"""The pipeline: expected pronunciation + heard phones -> graded feedback."""

from __future__ import annotations

from dataclasses import dataclass, field

from . import dictionary
from .align import AlignedPair, align
from .feedback import explain
from .ipa import to_units


class UnknownWordError(LookupError):
    pass


@dataclass
class Result:
    word: str
    expected_ipa: str  # pretty, with stress marks
    expected: list[str]
    heard: list[str]
    alignment: list[AlignedPair]
    score: int  # 0-100
    feedback: list[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "word": self.word,
            "expected_ipa": self.expected_ipa,
            "expected": self.expected,
            "heard": self.heard,
            "heard_ipa": "[" + "".join(self.heard) + "]",
            "alignment": [p.to_dict() for p in self.alignment],
            "score": self.score,
            "feedback": self.feedback,
        }


def score_alignment(pairs: list[AlignedPair], n_expected: int) -> int:
    """Share of expected sounds you got right; extra sounds cost half a sound.

    Kept deliberately simple so a learner can reason about it: "4 of 5 sounds
    right" = 80. Accent variants count as right.
    """
    if n_expected == 0:
        return 0
    good = sum(p.status in ("match", "accent") for p in pairs)
    extra = sum(p.status == "extra" for p in pairs)
    return max(0, round(100 * (good - 0.5 * extra) / n_expected))


def analyze(word: str, heard_phones: list[str]) -> Result:
    prons = dictionary.lookup(word)
    if not prons:
        raise UnknownWordError(word)

    heard = to_units(heard_phones)
    # Grade against whichever accepted pronunciation you were closest to.
    best = None
    for pron in prons:
        expected = to_units([p.ipa for p in pron])
        pairs, cost = align(expected, heard)
        if best is None or cost < best[0]:
            best = (cost, pron, expected, pairs)
    _, pron, expected, pairs = best

    feedback = []
    for idx, p in enumerate(pairs):
        note = explain(p.status, p.expected, p.heard)
        if note:
            note["index"] = idx
            feedback.append(note)

    return Result(
        word=word.strip().lower(),
        expected_ipa=dictionary.format_ipa(pron),
        expected=expected,
        heard=heard,
        alignment=pairs,
        score=score_alignment(pairs, len(expected)),
        feedback=feedback,
    )
