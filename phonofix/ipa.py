"""IPA helpers: turning raw phone strings into comparable units.

Speech models and dictionaries spell the "same" sound in slightly different
ways (``t͡ʃ`` vs ``tʃ``, ``oː`` vs ``o``, ``ɡ`` vs ``g``). Before we compare
anything we normalise both sides into the same set of *units*, where a unit is
one phoneme as an English speaker would count it (so the diphthong ``aɪ`` and
the affricate ``tʃ`` are one unit each, not two).
"""

from __future__ import annotations

import unicodedata

# Modifier letters / suprasegmentals we drop. They carry real phonetic detail
# (stress, length, aspiration), but none of them changes which English word you
# said, so keeping them would only produce noisy "errors".
_DROP_CHARS = set("ˈˌːˑʰʷʲˠˤ̃‿.|‖")

# Plain-ASCII look-alikes that some tools emit instead of the IPA character.
_CHAR_MAP = {
    "g": "ɡ",  # ASCII g -> IPA script g (U+0261)
    "ɝ": "ɚ",  # stressed vs unstressed r-coloured schwa: same phoneme in GA
    "ʧ": "tʃ",
    "ʤ": "dʒ",
}

# Two-symbol sequences that English treats as a single phoneme.
MULTI_UNITS = {
    "aɪ", "aʊ", "eɪ", "oʊ", "ɔɪ", "əʊ", "ɑɪ", "ɑʊ", "ɛɪ", "ɔʊ",
    "tʃ", "dʒ",
    "ɜɹ",  # British/espeak spelling of the r-coloured vowel -> becomes ɚ
}
_MULTI_REWRITE = {"ɜɹ": "ɚ"}


def _clean_symbol(sym: str) -> str:
    """Strip diacritics/modifiers from one symbol and map look-alikes."""
    out = []
    for ch in unicodedata.normalize("NFD", sym):
        if ch in _DROP_CHARS:
            continue
        if unicodedata.category(ch) == "Mn":  # combining marks: tie bars, nasalisation...
            continue
        out.append(ch)
    s = "".join(out)
    for src, dst in _CHAR_MAP.items():
        s = s.replace(src, dst)
    return s


def to_units(phones: list[str] | str) -> list[str]:
    """Normalise a phone sequence into a list of comparable units.

    Accepts either a list of symbols (``["t", "ʃ", "iː"]``) or a
    space-separated string. Adjacent symbols that form a known diphthong or
    affricate are merged, so ``["a", "ɪ"]`` and ``["aɪ"]`` both become
    ``["aɪ"]``.
    """
    if isinstance(phones, str):
        phones = phones.split()
    # Split everything into single characters first, then greedily re-merge.
    # This handles both "aɪ" given as one token and "a ɪ" given as two.
    chars: list[str] = []
    for p in phones:
        cleaned = _clean_symbol(p)
        if cleaned in _CHAR_MAP.values() and len(cleaned) > 1:
            chars.append(cleaned)  # already-merged affricate from ʧ/ʤ
        else:
            chars.extend(cleaned)

    units: list[str] = []
    i = 0
    while i < len(chars):
        pair = "".join(chars[i : i + 2])
        if len(chars[i]) == 1 and i + 1 < len(chars) and pair in MULTI_UNITS:
            units.append(_MULTI_REWRITE.get(pair, pair))
            i += 2
        else:
            units.append(_MULTI_REWRITE.get(chars[i], chars[i]))
            i += 1
    return units


# ---------------------------------------------------------------------------
# Accent-friendly equivalence
# ---------------------------------------------------------------------------
# Phonetics distinguishes *phonemic* differences (ship vs sheep: the word
# changes) from *phonetic* ones (a trilled vs an approximant r: same word, just
# a different accent). An accent-friendly coach should only flag the first
# kind. Each group below lists sounds that are interchangeable for an English
# listener; a substitution inside one group is reported as "accent variant",
# not as an error.
ACCENT_GROUPS: list[set[str]] = [
    {"ɹ", "r", "ɻ", "ʁ", "ʀ", "ɽ", "ɾ"},  # rhotic variants (trill, tap, uvular...)
    {"t", "ɾ", "ʔ"},  # American flap ("butter") / glottal stop ("bu'er")
    {"d", "ɾ"},
    {"l", "ɫ"},  # clear vs dark l
    {"ə", "ʌ", "ɐ", "ᵻ", "ɨ", "ɵ"},  # reduced / central vowels
    {"ɪ", "ᵻ"},
    {"ɚ", "ə", "ɜ", "ɐ"},  # rhotic vs non-rhotic accents ("butter" UK vs US)
    {"oʊ", "o", "əʊ", "ɔʊ"},  # monophthong vs diphthong o
    {"eɪ", "e", "ɛɪ"},
    {"aɪ", "ɑɪ"},
    {"aʊ", "ɑʊ"},
    {"ɑ", "ɒ", "a"},  # father/lot vowel varies a lot by region
    {"ɔ", "ɒ", "ɑ"},  # cot-caught merger
    {"u", "ʉ"},
    {"v", "ʋ"},  # common in Indian English; still heard as v
    {"w", "ʋ"},
]


def is_accent_variant(expected: str, heard: str) -> bool:
    return any(expected in g and heard in g for g in ACCENT_GROUPS)
