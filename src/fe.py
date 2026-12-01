"""Data Forward Encoding (DFE, Prammer and Patel, Algorithm 1) and bit-sliced scan cost counts.

Separate implementation from the paper text; no author code exists.
"""
import math

import numpy as np

SEGMENT = 64
COLUMNS = {"Dist": "trip_distance", "Fare": "fare_amount", "Tip": "tip_amount",
           "Tolls": "tolls_amount", "Total": "total_amount"}
QUANTILES = (0.25, 0.5, 0.75, 0.9, 0.95)


def bitlen(x):
    x = np.asarray(x, dtype=np.uint64)
    _, e = np.frexp(x.astype(np.float64))
    return np.where(x == 0, 0, e).astype(np.int64)


def int_width(max_value):
    return int(bitlen(np.array([max_value]))[0])


def dfe_width(w_int):
    b = w_int + 1
    while w_int > b - math.ceil(math.log2(b)) + 1:
        b += 1
    return b


def dfe_fields(b):
    lu = math.ceil(math.log2(b))
    return lu, b - lu


def dfe_encode(n, b):
    n = np.asarray(n, dtype=np.uint64)
    lu, ll = dfe_fields(b)
    bl = bitlen(n)
    if bl.size and bl.max() > ll + 1:
        raise ValueError("value out of DFE range for width %d" % b)
    pos = n > 0
    out = np.zeros(n.shape, dtype=np.uint64)
    blp = bl[pos].astype(np.uint64)
    low = (n[pos] - (np.uint64(1) << (blp - np.uint64(1)))) << (np.uint64(ll + 1) - blp)
    out[pos] = (blp << np.uint64(ll)) | low
    return out


def dfe_decode(code, b):
    code = np.asarray(code, dtype=np.uint64)
    lu, ll = dfe_fields(b)
    bl = (code >> np.uint64(ll)).astype(np.uint64)
    out = np.zeros(code.shape, dtype=np.uint64)
    pos = bl > 0
    blp = bl[pos]
    mask = np.uint64((1 << ll) - 1)
    out[pos] = ((code[pos] & mask) >> (np.uint64(ll + 1) - blp)) | (np.uint64(1) << (blp - np.uint64(1)))
    return out


def dfe_lt(c, b):
    """Bits from the MSB that decide any comparison against c (Section 3.4); 0 still needs the upper field."""
    lu, _ = dfe_fields(b)
    bl = int(bitlen(np.array([c]))[0])
    return lu if bl == 0 else lu + bl - 1


def decide_bits(codes, c_code, width, limit):
    """Per value: bits read until the first bit that differs from the constant, capped at limit."""
    diff = codes ^ np.uint64(c_code)
    k = width - bitlen(diff) + 1
    k = np.where(diff == 0, limit, k)
    return np.minimum(k, limit)


def segment_bits_per_value(per_value_bits, s):
    """A bit-parallel segment of 64 values stops only when every value in it is decided."""
    n = per_value_bits.size // SEGMENT * SEGMENT
    strata = -(-per_value_bits[:n].reshape(-1, SEGMENT) // s)
    return float(strata.max(axis=1).mean() * s)


def scan_costs(values, c, s):
    """Bits read per value for 'd > c' under INT, DFE and patched INT (exceptions above the p99 width)."""
    values = np.asarray(values, dtype=np.uint64)
    w = int_width(int(values.max()))
    b = dfe_width(w)
    out = {"w_int": w, "w_dfe": b}
    out["INT"] = segment_bits_per_value(decide_bits(values, c, w, w), s)
    dfe = dfe_encode(values, b)
    lt = dfe_lt(c, b)
    out["lt_c"] = lt
    out["DFE"] = segment_bits_per_value(decide_bits(dfe, int(dfe_encode(np.array([c]), b)[0]), b, lt), s)
    p99 = int(np.quantile(values, 0.99, method="lower"))
    wp = max(int_width(p99), 1)
    sentinel = np.uint64((1 << wp) - 1)
    inband = np.minimum(values, sentinel)
    n_exc = int((values > sentinel).sum())
    n = values.size // SEGMENT * SEGMENT
    exc_in_scope = int((values[:n] > sentinel).sum())
    inband_bits = segment_bits_per_value(decide_bits(inband, min(c, int(sentinel)), wp, wp), s)
    out["w_patch"] = wp
    out["exceptions"] = n_exc
    out["PATCH"] = inband_bits + exc_in_scope * (w + int(math.log2(SEGMENT))) / n
    return out


def load_column(path, column):
    import pyarrow.parquet as pq
    x = pq.read_table(path, columns=[column]).column(0).to_numpy(zero_copy_only=False)
    x = np.asarray(x, dtype=np.float64)
    x = x[np.isfinite(x) & (x >= 0)]
    return np.rint(x * 100).astype(np.uint64)
