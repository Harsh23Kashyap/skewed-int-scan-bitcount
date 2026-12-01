import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import fe  # noqa: E402


def test_paper_examples_dfe16():
    assert fe.dfe_lt(2, 16) == 5
    assert fe.dfe_lt(9, 16) == 7
    assert int(fe.dfe_encode(np.array([2]), 16)[0]) >> 11 == 0b00100
    assert int(fe.dfe_encode(np.array([9]), 16)[0]) >> 9 == 0b0100001


def test_table3_widths():
    maxima = {"FEC.Amt": (125_000_000, 27, 31), "Home.mW": (10_760_000, 24, 28), "Taxi.Dist": (38_970_000, 26, 30),
              "Taxi.Fare": (40_110_000, 26, 30), "Taxi.Tip": (140_020, 18, 22), "Taxi.Tolls": (91_190, 17, 21),
              "Taxi.Total": (40_110_000, 26, 30)}
    for name, (m, w, b) in maxima.items():
        assert fe.int_width(m) == w, name
        assert fe.dfe_width(w) == b, name


def test_reversible_and_order_preserving_exhaustive_b12():
    b = 12
    n = np.arange(0, 2 ** (b - 4 + 1), dtype=np.uint64)
    codes = fe.dfe_encode(n, b)
    assert np.array_equal(fe.dfe_decode(codes, b), n)
    assert np.all(np.diff(codes.astype(np.int64)) > 0)


def test_out_of_range_rejected():
    with pytest.raises(ValueError):
        fe.dfe_encode(np.array([2 ** 10]), 12)


def test_prefix_of_decide_bits_gives_true_comparison():
    rng = np.random.default_rng(0)
    v = rng.integers(0, 2 ** 13, 5000).astype(np.uint64)
    b = fe.dfe_width(13)
    codes = fe.dfe_encode(v, b)
    for c in (0, 1, 2, 9, 300, 8000):
        cc = int(fe.dfe_encode(np.array([c]), b)[0])
        k = fe.decide_bits(codes, cc, b, fe.dfe_lt(c, b))
        shift = (b - k).astype(np.uint64)
        pa, pc = codes >> shift, np.uint64(cc) >> shift
        greater = (pa > pc)
        assert np.array_equal(greater, v > c)
        assert np.all((pa == pc) == (v == c))


def test_segment_takes_max():
    bits = np.array([1] * 63 + [13] * 1 + [2] * 64)
    assert fe.segment_bits_per_value(bits, 4) == (16 + 4) / 2


def test_patch_cost_counts_exceptions():
    v = np.array([10 ** 6] * 10 + [1] * 6400, dtype=np.uint64)
    r = fe.scan_costs(v, 0, 4)
    assert r["exceptions"] == 10 and r["w_patch"] == 1
    assert r["PATCH"] > 4
