from phonofix.align import align, feature_distance


def statuses(exp, heard):
    pairs, _ = align(exp.split(), heard.split())
    return [(p.expected, p.heard, p.status) for p in pairs]


def test_perfect():
    assert all(s == "match" for _, _, s in statuses("θ ɪ ŋ k", "θ ɪ ŋ k"))


def test_substitution():
    assert statuses("θ ɪ ŋ k", "t ɪ ŋ k")[0] == ("θ", "t", "substitution")


def test_missing_and_extra():
    assert ("k", None, "missing") in statuses("θ ɪ ŋ k", "θ ɪ ŋ")
    assert (None, "ɛ", "extra") in statuses("s t ɹ i t", "ɛ s t ɹ i t")


def test_similar_sounds_pair_up_instead_of_indels():
    # "think" said as "sink": θ should pair with s, not be deleted.
    assert statuses("θ ɪ ŋ k", "s ɪ ŋ k")[0] == ("θ", "s", "substitution")


def test_feature_distance_orders_sounds_sensibly():
    assert feature_distance("θ", "t") < feature_distance("θ", "m")
    assert feature_distance("p", "b") < feature_distance("p", "a")
    assert feature_distance("k", "k") == 0
