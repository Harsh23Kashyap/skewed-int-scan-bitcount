"""Baseline fidelity and discriminating-power check on the January 2022 development slice."""
import json
import math
import os
import sys

import numpy as np
import pyarrow.parquet as pq

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, os.path.join(PKG, "..", "..", "toolkit"))
import fe  # noqa: E402
from prt import integrity  # noqa: E402

DATA = os.path.join(PKG, "..", "..", "cache", "datasets", "nyc-tlc-yellow-2022", "yellow_tripdata_2022-01.parquet")
OUT = os.path.join(PKG, "results", "baseline")
T95 = {2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228, 11: 2.201}


def main():
    res = {"input": os.path.basename(DATA), "input_sha256": integrity.sha256_file(DATA)}
    t3 = {"FEC.Amt": (125_000_000, 27, 31), "Home.mW": (10_760_000, 24, 28), "Taxi.Dist": (38_970_000, 26, 30),
          "Taxi.Fare": (40_110_000, 26, 30), "Taxi.Tip": (140_020, 18, 22), "Taxi.Tolls": (91_190, 17, 21),
          "Taxi.Total": (40_110_000, 26, 30)}
    res["R1_int_match"] = sum(fe.int_width(m) == w for m, w, _ in t3.values())
    res["R1_dfe_match"] = sum(fe.dfe_width(w) == b for _, w, b in t3.values())
    res["R1_rows"] = len(t3)

    cols = {}
    for short, name in fe.COLUMNS.items():
        v = fe.load_column(DATA, name)
        w = fe.int_width(int(v.max()))
        b = fe.dfe_width(w)
        codes = fe.dfe_encode(v, b)
        order = np.argsort(v, kind="stable")
        sv, sc = v[order], codes[order]
        cols[short] = {"rows": int(v.size), "max": int(v.max()), "w_int": w, "w_dfe": b,
                       "decode_failures": int((fe.dfe_decode(codes, b) != v).sum()),
                       "order_violations": int(((np.diff(sc.astype(np.int64)) <= 0) & (np.diff(sv.astype(np.int64)) > 0)).sum()
                                               + ((np.diff(sc.astype(np.int64)) != 0) & (np.diff(sv.astype(np.int64)) == 0)).sum())}
        cells = {}
        for s in (4, 8):
            for q in fe.QUANTILES:
                c = int(np.quantile(v, q, method="lower"))
                cells[f"s{s}_q{q}"] = dict(fe.scan_costs(v, c, s), c=c)
        cols[short]["scan"] = cells
        if short == "Tip":
            p99 = int(np.quantile(v, 0.99, method="lower"))
            res["R2"] = {"p99_cents": p99, "int_bits": fe.int_width(p99), "dfe_bits": fe.dfe_width(fe.int_width(p99))}
    res["columns"] = cols
    res["R4_dfe_lt_int_at_median_s4"] = sum(cols[k]["scan"]["s4_q0.5"]["DFE"] < cols[k]["scan"]["s4_q0.5"]["INT"] for k in cols)

    # Discriminating power: split January into 4 contiguous row blocks, compute the primary statistic per block,
    # and find the smallest number of months whose 95% interval half-width on log R is at most log(1.05).
    tbl = pq.read_table(DATA, columns=list(fe.COLUMNS.values()))
    n = tbl.num_rows
    logr = []
    for i in range(4):
        part = tbl.slice(i * n // 4, (i + 1) * n // 4 - i * n // 4)
        per_col = []
        for name in fe.COLUMNS.values():
            x = np.asarray(part.column(name).to_numpy(zero_copy_only=False), dtype=np.float64)
            x = x[np.isfinite(x) & (x >= 0)]
            v = np.rint(x * 100).astype(np.uint64)
            pt = dt = 0.0
            for q in fe.QUANTILES:
                r = fe.scan_costs(v, int(np.quantile(v, q, method="lower")), 4)
                pt += r["PATCH"]
                dt += r["DFE"]
            per_col.append(math.log(pt / dt))
        logr.append(float(np.mean(per_col)))
    sd = float(np.std(logr, ddof=1))
    need = next((k for k in range(3, 12) if T95[k - 1] * sd / math.sqrt(k) <= math.log(1.05)), None)
    res["power"] = {"block_log_R": logr, "block_R_geomean": math.exp(float(np.mean(logr))), "sd_log_R": sd,
                    "half_width_floor_log": math.log(1.05), "months_needed": need}

    with integrity.open_new(os.path.join(OUT, "baseline-dev.json"), "x") as f:
        json.dump(res, f, indent=1)
    print(json.dumps({k: res[k] for k in ("R1_int_match", "R1_dfe_match", "R2", "R4_dfe_lt_int_at_median_s4", "power")}, indent=1))


if __name__ == "__main__":
    main()
