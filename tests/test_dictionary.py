from phonofix.dictionary import format_ipa, lookup


def ipa(word):
    return [format_ipa(p) for p in lookup(word)]


def test_simple_word():
    assert ipa("think") == ["/θɪŋk/"]


def test_schwa_vs_wedge_depends_on_stress():
    # AH0 -> ə, AH1 -> ʌ
    assert ipa("about") == ["/əˈbaʊt/"]
    assert "/kʌp/" in ipa("cup")


def test_stress_mark_goes_before_the_onset():
    assert ipa("extra") == ["/ˈɛkstɹə/"]
    assert "/kənˈstɹʌkt/" in ipa("construct")


def test_multiple_pronunciations():
    assert set(ipa("either")) == {"/ˈiðɚ/", "/ˈaɪðɚ/"}


def test_unknown_word():
    assert lookup("qwzxv") == []
