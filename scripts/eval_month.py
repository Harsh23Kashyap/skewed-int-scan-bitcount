"""Primary and secondary counts for one month of 2022 Yellow Taxi data. Called by run_eval.py, one receipt per month."""
import json
import math
import os
import sys

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
import fe  # noqa: E402


def spearman(x, y):
    rx = np.argsort(np.argsort(x, kind="stable"), kind="stable").astype(float)
    ry = np.argsort(np.argsort(y, kind="stable"), kind="stable").astype(float)
    return float(np.corrcoef(rx, ry)[0, 1])


def month_stats(path):
    out = {"columns": {}}
    for short, name in fe.COLUMNS.items():
        v = fe.load_column(path, name)
        col = {"rows": int(v.size), "max": int(v.max()), "cells": {}}
        for s in (4, 8):
            for q in fe.QUANTILES:
                c = int(np.quantile(v, q, method="lower"))
                col["cells"][f"s{s}_q{q}"] = dict(fe.scan_costs(v, c, s), c=c)
        out["columns"][short] = col
    for s in (4, 8):
        logs = []
        for col in out["columns"].values():
            pt = sum(col["cells"][f"s{s}_q{q}"]["PATCH"] for q in fe.QUANTILES)
            dt = sum(col["cells"][f"s{s}_q{q}"]["DFE"] for q in fe.QUANTILES)
            logs.append(math.log(pt / dt))
        out[f"log_R_s{s}"] = float(np.mean(logs))
        cells = [c for col in out["columns"].values() for k, c in col["cells"].items() if k.startswith(f"s{s}_")]
        out[f"mechanism_rho_s{s}"] = spearman([c["lt_c"] - c["w_patch"] for c in cells],
                                              [math.log(c["PATCH"] / c["DFE"]) for c in cells])
    return out


if __name__ == "__main__":
    path, dest = sys.argv[1], sys.argv[2]
    with open(dest, "x") as f:
        json.dump(month_stats(path), f, indent=1)
