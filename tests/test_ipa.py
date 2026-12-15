from phonofix.ipa import is_accent_variant, to_units


def test_merges_diphthongs_and_affricates():
    assert to_units("tʃ a ɪ l d") == ["tʃ", "aɪ", "l", "d"]
    assert to_units(["aɪ"]) == ["aɪ"]


def test_strips_diacritics_and_stress():
    assert to_units("t͡ʃ ˈiː z") == ["tʃ", "i", "z"]
    assert to_units("pʰ æ̃ n") == ["p", "æ", "n"]


def test_ascii_g_becomes_ipa_g():
    assert to_units("g oʊ") == ["ɡ", "oʊ"]


def test_r_coloured_vowel_spellings_unify():
    assert to_units("b ɜː ɹ d") == ["b", "ɚ", "d"]
    assert to_units("ɝ") == ["ɚ"]


def test_accent_variants():
    assert is_accent_variant("ɹ", "r")  # trilled r
    assert is_accent_variant("t", "ɾ")  # American flap
    assert is_accent_variant("oʊ", "o")  # monophthong
    assert not is_accent_variant("i", "ɪ")  # sheep vs ship is a real difference
    assert not is_accent_variant("θ", "t")
