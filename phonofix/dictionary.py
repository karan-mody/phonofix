"""Expected pronunciations from the CMU Pronouncing Dictionary.

CMUdict spells words in ARPAbet (``THINK -> TH IH1 NG K``), an ASCII phone
set designed for American English. We convert it to IPA so it can be compared
with what the speech model hears, which is IPA.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import cmudict

# ARPAbet -> IPA (General American). Stress digits are handled separately.
ARPABET_TO_IPA = {
    "AA": "ɑ", "AE": "æ", "AH": "ʌ", "AO": "ɔ", "AW": "aʊ", "AY": "aɪ",
    "EH": "ɛ", "ER": "ɚ", "EY": "eɪ", "IH": "ɪ", "IY": "i", "OW": "oʊ",
    "OY": "ɔɪ", "UH": "ʊ", "UW": "u",
    "B": "b", "CH": "tʃ", "D": "d", "DH": "ð", "F": "f", "G": "ɡ",
    "HH": "h", "JH": "dʒ", "K": "k", "L": "l", "M": "m", "N": "n",
    "NG": "ŋ", "P": "p", "R": "ɹ", "S": "s", "SH": "ʃ", "T": "t",
    "TH": "θ", "V": "v", "W": "w", "Y": "j", "Z": "z", "ZH": "ʒ",
}


@dataclass(frozen=True)
class Phone:
    ipa: str
    stress: int | None = None  # 1 primary, 2 secondary, 0 unstressed, None for consonants


def arpabet_to_ipa(arpa: list[str]) -> list[Phone]:
    phones = []
    for sym in arpa:
        base, stress = sym.rstrip("012"), sym[len(sym.rstrip("012")):]
        stress_val = int(stress) if stress else None
        ipa = ARPABET_TO_IPA[base]
        # Unstressed AH is a schwa (the "a" in "about"), stressed AH is the
        # wedge vowel in "cut". CMUdict uses one symbol for both.
        if base == "AH" and stress_val == 0:
            ipa = "ə"
        phones.append(Phone(ipa, stress_val))
    return phones


@lru_cache(maxsize=1)
def _cmu() -> dict[str, list[list[str]]]:
    return cmudict.dict()


def lookup(word: str) -> list[list[Phone]]:
    """All dictionary pronunciations of ``word`` as IPA (empty if unknown).

    Many words have more than one accepted pronunciation (``either``,
    ``tomato``), so we return all of them and later score against whichever
    one the speaker was closest to.
    """
    entries = _cmu().get(word.strip().lower(), [])
    return [arpabet_to_ipa(e) for e in entries]


# Consonant clusters that can begin an English syllable. Used to put stress
# marks where IPA wants them: before the whole syllable, not just the vowel
# (``/əˈbaʊt/``, not ``/əbˈaʊt/``). This is the "maximal onset principle".
_LEGAL_ONSETS = {
    ("p", "l"), ("b", "l"), ("k", "l"), ("ɡ", "l"), ("f", "l"), ("s", "l"),
    ("p", "ɹ"), ("b", "ɹ"), ("t", "ɹ"), ("d", "ɹ"), ("k", "ɹ"), ("ɡ", "ɹ"),
    ("f", "ɹ"), ("θ", "ɹ"), ("ʃ", "ɹ"), ("s", "p"), ("s", "t"), ("s", "k"),
    ("s", "m"), ("s", "n"), ("s", "w"), ("t", "w"), ("d", "w"), ("k", "w"),
    ("ɡ", "w"), ("θ", "w"), ("s", "p", "l"), ("s", "p", "ɹ"), ("s", "t", "ɹ"),
    ("s", "k", "ɹ"), ("s", "k", "w"), ("p", "j"), ("b", "j"), ("k", "j"),
    ("f", "j"), ("m", "j"), ("h", "j"), ("v", "j"),
}


def _onset_start(phones: list[Phone], vowel_idx: int) -> int:
    """Index where the syllable containing ``phones[vowel_idx]`` begins."""
    start = vowel_idx
    while start > 0 and phones[start - 1].stress is None:
        cluster = tuple(p.ipa for p in phones[start - 1 : vowel_idx])
        if len(cluster) == 1 and cluster[0] != "ŋ" or cluster in _LEGAL_ONSETS:
            start -= 1
        else:
            break
    return start


def format_ipa(phones: list[Phone]) -> str:
    """Human-readable IPA with stress marks, e.g. ``/əˈbaʊt/``."""
    marks: dict[int, str] = {}
    for i, p in enumerate(phones):
        if p.stress in (1, 2):
            marks[_onset_start(phones, i)] = "ˈ" if p.stress == 1 else "ˌ"
    # Single-syllable words conventionally don't show a stress mark.
    if sum(p.stress is not None for p in phones) <= 1:
        marks = {}
    return "/" + "".join(marks.get(i, "") + p.ipa for i, p in enumerate(phones)) + "/"
