"""Tests for the tick formatters in `src/viz.py`.

The charts themselves are reviewed by looking at them.
"""

import pytest

from src import viz


@pytest.mark.parametrize(
    ("value", "expected"),
    [(850, "$850"), (2500, "$2.5k"), (100000, "$100k")],
)
def test_dollar_ticks_are_shortened_by_magnitude(value, expected):
    assert viz.usd_short(value) == expected


@pytest.mark.parametrize(
    ("value", "expected"), [(-1.0, "×0.1"), (0.0, "×1"), (1.0, "×10")]
)
def test_a_log_change_reads_as_a_multiple(value, expected):
    assert viz.log10_multiple(value) == expected
