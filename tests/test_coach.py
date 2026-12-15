import pytest

from phonofix.coach import UnknownWordError, analyze


def test_perfect_score():
    r = analyze("think", ["θ", "ɪ", "ŋ", "k"])
    assert r.score == 100 and r.feedback == []


def test_th_stopping_gets_explained():
    r = analyze("think", ["t", "ɪ", "ŋ", "k"])
    assert r.score == 75
    fb = r.feedback[0]
    assert "/θ/" in fb["headline"] and "/t/" in fb["headline"]
    assert any("fricative" in d for d in fb["details"])
    assert fb["tip"]


def test_accent_variant_is_not_penalised():
    r = analyze("water", "w ɔ ɾ ɚ".split())
    assert r.score == 100
    assert any(p.status == "accent" for p in r.alignment)


def test_picks_closest_pronunciation():
    assert analyze("either", "aɪ ð ɚ".split()).score == 100
    assert analyze("either", "i ð ɚ".split()).score == 100


def test_vowel_feedback():
    r = analyze("sheep", "ʃ ɪ p".split())
    assert "high" in " ".join(r.feedback[0]["details"])


def test_unknown_word():
    with pytest.raises(UnknownWordError):
        analyze("qwzxv", ["a"])
