"""Core utilities for the project."""


def normalize_score(value: float, lower: float = 0.0, upper: float = 1.0) -> float:
    """Clamp a numeric score into an inclusive range."""
    if lower > upper:
        raise ValueError("lower must be <= upper")
    return max(lower, min(value, upper))
