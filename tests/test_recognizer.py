import numpy as np

from phonofix.recognizer import ctc_greedy_decode


def test_ctc_collapses_repeats_and_drops_blanks():
    vocab = {0: "<pad>", 1: "θ", 2: "ɪ", 3: "ŋ", 4: "k"}
    frames = [0, 0, 1, 1, 0, 2, 2, 2, 3, 0, 4, 0, 4]  # last k-blank-k = two k's
    logits = np.eye(5)[frames]
    assert ctc_greedy_decode(logits, vocab, blank_id=0) == ["θ", "ɪ", "ŋ", "k", "k"]


def test_ctc_skips_special_tokens():
    vocab = {0: "<pad>", 1: "<unk>", 2: "a"}
    logits = np.eye(3)[[1, 2, 0]]
    assert ctc_greedy_decode(logits, vocab, blank_id=0) == ["a"]
