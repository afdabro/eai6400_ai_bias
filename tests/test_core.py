from eai6400_ai_bias.core import normalize_score


def test_normalize_score_clamps_values() -> None:
    assert normalize_score(-1.0) == 0.0
    assert normalize_score(0.5) == 0.5
    assert normalize_score(2.0) == 1.0


def test_normalize_score_invalid_range() -> None:
    try:
        normalize_score(0.5, lower=2.0, upper=1.0)
    except ValueError:
        pass
    else:
        raise AssertionError("Expected ValueError for invalid bounds.")
