"""Human-readable explanations of pronunciation differences.

Telling a learner "you said [t] instead of [θ]" is only half useful. This
module explains *what changed in the mouth* by comparing the two sounds'
articulatory descriptions (the same voicing / place / manner and
height / backness / rounding charts you learn in an intro phonetics class),
and adds a concrete tip for the sounds English learners most often find hard.
"""

from __future__ import annotations

# (voicing, place, manner) for consonants
CONSONANTS: dict[str, tuple[str, str, str]] = {
    "p": ("voiceless", "both lips", "stop"), "b": ("voiced", "both lips", "stop"),
    "m": ("voiced", "both lips", "nasal"), "w": ("voiced", "both lips", "glide"),
    "f": ("voiceless", "your bottom lip and top teeth", "fricative"), "v": ("voiced", "your bottom lip and top teeth", "fricative"),
    "ʋ": ("voiced", "your bottom lip and top teeth", "approximant"),
    "θ": ("voiceless", "your tongue between your teeth", "fricative"),
    "ð": ("voiced", "your tongue between your teeth", "fricative"),
    "t": ("voiceless", "your tongue tip on the gum ridge", "stop"),
    "d": ("voiced", "your tongue tip on the gum ridge", "stop"),
    "s": ("voiceless", "your tongue tip on the gum ridge", "fricative"),
    "z": ("voiced", "your tongue tip on the gum ridge", "fricative"),
    "n": ("voiced", "your tongue tip on the gum ridge", "nasal"),
    "l": ("voiced", "your tongue tip on the gum ridge", "lateral"),
    "ɹ": ("voiced", "your tongue bunched up behind the gum ridge", "approximant"),
    "r": ("voiced", "your tongue tip on the gum ridge", "trill"),
    "ɾ": ("voiced", "your tongue tip on the gum ridge", "tap"),
    "ʃ": ("voiceless", "your tongue just behind the gum ridge", "fricative"),
    "ʒ": ("voiced", "your tongue just behind the gum ridge", "fricative"),
    "tʃ": ("voiceless", "your tongue just behind the gum ridge", "affricate"),
    "dʒ": ("voiced", "your tongue just behind the gum ridge", "affricate"),
    "j": ("voiced", "your tongue raised toward the hard palate", "glide"),
    "k": ("voiceless", "the back of your tongue on the soft palate", "stop"),
    "ɡ": ("voiced", "the back of your tongue on the soft palate", "stop"),
    "ŋ": ("voiced", "the back of your tongue on the soft palate", "nasal"),
    "x": ("voiceless", "the back of your tongue on the soft palate", "fricative"),
    "h": ("voiceless", "your throat", "fricative"),
    "ʔ": ("voiceless", "your throat", "stop"),
}

# (height, backness, rounded) for vowels; diphthongs use their starting point
VOWELS: dict[str, tuple[str, str, bool]] = {
    "i": ("high", "front", False), "ɪ": ("near-high", "front", False),
    "e": ("mid", "front", False), "eɪ": ("mid", "front", False),
    "ɛ": ("low-mid", "front", False), "æ": ("low", "front", False),
    "a": ("low", "front", False), "aɪ": ("low", "front", False), "aʊ": ("low", "front", False),
    "ə": ("mid", "central", False), "ɚ": ("mid", "central", False),
    "ʌ": ("low-mid", "back", False), "ɜ": ("low-mid", "central", False),
    "u": ("high", "back", True), "ʊ": ("near-high", "back", True),
    "o": ("mid", "back", True), "oʊ": ("mid", "back", True),
    "ɔ": ("low-mid", "back", True), "ɔɪ": ("low-mid", "back", True),
    "ɑ": ("low", "back", False), "ɒ": ("low", "back", True),
    "y": ("high", "front", True), "ø": ("mid", "front", True),
}

EXAMPLE_WORDS = {
    "θ": "think", "ð": "this", "ɹ": "red", "l": "light", "v": "very", "w": "wet",
    "z": "zoo", "ʒ": "measure", "ʃ": "she", "tʃ": "chair", "dʒ": "jump", "ŋ": "sing",
    "h": "hat", "j": "yes", "i": "see", "ɪ": "sit", "eɪ": "say", "ɛ": "bed",
    "æ": "cat", "ʌ": "cup", "ə": "about", "ɑ": "father", "ɔ": "thought",
    "oʊ": "go", "ʊ": "book", "u": "food", "aɪ": "my", "aʊ": "now", "ɔɪ": "boy",
    "ɚ": "butter", "p": "pen", "b": "bed", "t": "top", "d": "dog", "k": "cat",
    "ɡ": "go", "f": "fan", "s": "sun", "m": "man", "n": "no",
}

# Concrete coaching for the sounds that trip up English learners most.
TIPS = {
    "θ": "Put the tip of your tongue lightly between your teeth and blow air out. No voice, and don't stop the air.",
    "ð": "Same tongue position as θ (tongue between the teeth), but turn your voice on. You should feel a buzz.",
    "ɹ": "Curl or bunch your tongue back without touching the roof of your mouth, and round your lips a little. Don't tap or trill.",
    "l": "Press the tongue tip on the ridge behind your top teeth and let air flow around the sides.",
    "v": "Rest your top teeth on your bottom lip and hum through it. Your lips shouldn't come together like for w or b.",
    "w": "Round your lips into a small circle, then open them. Your teeth shouldn't touch your lip like for v.",
    "z": "Like s, but with your voice on. Hold your throat and you should feel it buzz.",
    "ʒ": "Like ʃ ('sh') but voiced, as in 'measure'.",
    "ŋ": "Raise the back of your tongue to the soft palate and hum through your nose. Don't add a 'g' after it.",
    "ɪ": "Shorter and more relaxed than 'ee'. Your mouth opens slightly and the tongue drops a little (sit, not seat).",
    "i": "Spread your lips and push your tongue high and forward, like a smile (seat, not sit).",
    "æ": "Drop your jaw more than for 'e' and spread your lips. It's the vowel in 'cat'.",
    "ʌ": "A short, relaxed 'uh' with the mouth half open (cup).",
    "ʊ": "Short and relaxed, with lips loosely rounded (book, not boot).",
    "u": "Lips tightly rounded, tongue high and back (boot, not book).",
    "eɪ": "Start at 'e' and glide up toward 'ee' (say).",
    "oʊ": "Start at 'o' and glide toward 'oo' while rounding more (go).",
    "h": "Just a breath of air from the throat before the vowel.",
    "ɚ": "An r-coloured 'uh': keep the tongue bunched like in 'r' through the whole vowel.",
}


def _consonant_diff(exp: str, got: str) -> list[str]:
    e, g = CONSONANTS[exp], CONSONANTS[got]
    notes = []
    if e[0] != g[0]:
        notes.append(f"It should be {e[0]} (vocal cords {'vibrating' if e[0] == 'voiced' else 'still'}), but yours was {g[0]}.")
    if e[1] != g[1]:
        notes.append(f"It's made with {e[1]}, not {g[1]}.")
    if e[2] != g[2]:
        notes.append(f"It's a {e[2]}, but you made a {g[2]}.")
    return notes


def _vowel_diff(exp: str, got: str) -> list[str]:
    e, g = VOWELS[exp], VOWELS[got]
    notes = []
    if e[0] != g[0]:
        notes.append(f"Your tongue should be {e[0]} in the mouth, not {g[0]}.")
    if e[1] != g[1]:
        notes.append(f"The tongue should be toward the {e[1]}, not the {g[1]}.")
    if e[2] != g[2]:
        notes.append("Round your lips." if e[2] else "Don't round your lips.")
    return notes


def _ref(sound: str) -> str:
    word = EXAMPLE_WORDS.get(sound)
    return f"/{sound}/ (as in “{word}”)" if word else f"/{sound}/"


def explain(status: str, expected: str | None, heard: str | None) -> dict | None:
    """Explanation for one aligned pair, or None if it was fine."""
    if status in ("match", "accent"):
        return None
    if status == "missing":
        headline = f"You skipped {_ref(expected)}."
        details: list[str] = []
    elif status == "extra":
        headline = f"You added an extra /{heard}/."
        details = ["Learners often slip a short vowel between or after consonants (“e-street”, “bed-uh”). Go straight to the next sound."] if heard in VOWELS else []
    else:
        headline = f"Expected {_ref(expected)}, but it sounded like {_ref(heard)}."
        if expected in CONSONANTS and heard in CONSONANTS:
            details = _consonant_diff(expected, heard)
        elif expected in VOWELS and heard in VOWELS:
            details = _vowel_diff(expected, heard)
        else:
            details = []
    target = expected if expected else None
    return {
        "headline": headline,
        "details": details,
        "tip": TIPS.get(target) if target else None,
    }
