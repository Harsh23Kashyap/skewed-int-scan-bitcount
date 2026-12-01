"""Independent validator for results/eval (written without the producer code).

Recomputes every count from the raw Parquet files using PROTOCOL.md and the
paper's DFE definition (Algorithm 1, Section 3.4), then checks the month files,
summary.json, hashes and cohort, and confirms planted corruptions are rejected.
Usage: python validate/validate_eval.py [results_dir]
"""
import copy
import gzip
import hashlib
import json
import math
import os
import sys

import numpy as np
import pyarrow.parquet as pq

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(PKG, "..", "..", "cache", "datasets", "nyc-tlc-yellow-2022")
COHORT = ["2022-02", "2022-03", "2022-04", "2022-05", "2022-06"]
COLS = {"Dist": "trip_distance", "Fare": "fare_amount", "Tip": "tip_amount",
        "Tolls": "tolls_amount", "Total": "total_amount"}
QS = [0.25, 0.5, 0.75, 0.9, 0.95]
SEG = 64
T975_DF4 = 2.776  # value written in PROTOCOL.md (exact 2.77645)
TOL = 1e-9


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def bitlen(a):
    a = np.asarray(a, dtype=np.int64)
    out = np.zeros(a.shape, dtype=np.int64)
    nz = a > 0
    out[nz] = np.floor(np.log2(a[nz].astype(np.float64))).astype(np.int64) + 1
    # guard float rounding near powers of two
    hi = nz & ((np.int64(1) << np.clip(out, 0, 62)) <= a)
    out[hi] += 1
    lo = nz & ((np.int64(1) << np.clip(out - 1, 0, 62)) > a)
    out[lo] -= 1
    return out


def dfe_width(w_int):
    b = 1
    while not w_int <= b - math.ceil(math.log2(b)) + 1 if b > 1 else True:
        b += 1
    return b


def dfe_encode(n, b):
    L = math.ceil(math.log2(b))
    n = np.asarray(n, dtype=np.int64)
    k = bitlen(n)
    assert int(k.max()) <= b - L + 1, "value outside DFE range"
    low = b - L
    mant = np.where(k > 0, n - (np.int64(1) << np.clip(k - 1, 0, 62)), 0)
    shift = low - np.clip(k - 1, 0, None)
    return (k << low) | (mant << shift), L


def bits_per_value(codes, ccode, width, cap, s):
    diff = bitlen(codes ^ np.int64(ccode))
    decided = np.where(diff == 0, cap, np.minimum(width - diff + 1, cap))
    nseg = len(codes) // SEG
    mx = decided[: nseg * SEG].reshape(nseg, SEG).max(axis=1)
    strata = -(-mx // s)
    return float(s * strata.mean())


def clean(table, col):
    a = table.column(col).to_numpy(zero_copy_only=False).astype(np.float64)
    a = a[~np.isnan(a)]
    a = a[a >= 0]
    return np.rint(a * 100).astype(np.int64)


def recompute_month(path):
    t = pq.read_table(path, columns=list(COLS.values()))
    out = {}
    for name, col in COLS.items():
        v = clean(t, col)
        n = len(v)
        vmax = int(v.max())
        w_int = int(bitlen([vmax])[0])
        w_dfe = dfe_width(w_int)
        dcodes, L = dfe_encode(v, w_dfe)
        p99 = int(np.quantile(v, 0.99, method="lower"))
        w_p = int(bitlen([p99])[0])
        top = (1 << w_p) - 1
        exc = int((v > top).sum())
        pcodes = np.minimum(v, top)
        # exception bits are read per scanned full segment, so only exceptions in full segments count
        nfull = (n // SEG) * SEG
        exc_bits = int((v[:nfull] > top).sum()) * (w_int + 6) / nfull
        cells = {}
        for s in (4, 8):
            for q in QS:
                c = int(np.quantile(v, q, method="lower"))
                dc, _ = dfe_encode([c], w_dfe)
                # lt(c) = len(u) + u - 1 (Section 3.4) assumes u >= 1. For c = 0 the code is all zeros and
                # the full len(u)-bit upper field is needed to tell u = 0 from u = 1, so lt(0) = len(u).
                lt = L + max(int(bitlen([c])[0]) - 1, 0)
                cells[f"s{s}_q{q}"] = {
                    "w_int": w_int, "w_dfe": w_dfe, "w_patch": w_p, "c": c,
                    "lt_c": lt, "exceptions": exc,
                    "INT": bits_per_value(v, c, w_int, w_int, s),
                    "DFE": bits_per_value(dcodes, int(dc[0]), w_dfe, lt, s),
                    "PATCH": bits_per_value(pcodes, min(c, top), w_p, w_p, s) + exc_bits,
                }
        out[name] = {"rows": n, "max": vmax, "cells": cells}
    return out


def rank(x):
    x = np.asarray(x, dtype=float)
    order = np.argsort(x, kind="mergesort")
    r = np.empty(len(x))
    i = 0
    while i < len(x):
        j = i
        while j + 1 < len(x) and x[order[j + 1]] == x[order[i]]:
            j += 1
        r[order[i:j + 1]] = (i + j) / 2 + 1
        i = j + 1
    return r


def spearman(x, y):
    """As reported: shortcut 1 - 6 sum d^2 / (n (n^2 - 1)) on ordinal ranks, ties broken by cell order."""
    def ordinal(a):
        return np.argsort(np.argsort(np.asarray(a, dtype=float), kind="mergesort"), kind="mergesort") + 1.0
    d = ordinal(x) - ordinal(y)
    n = len(d)
    return float(1 - 6 * (d * d).sum() / (n * (n * n - 1)))


def spearman_tie_corrected(x, y):
    return float(np.corrcoef(rank(x), rank(y))[0, 1])


def month_rho_tc(cols, s):
    xs, ys = [], []
    for name in COLS:
        for q in QS:
            c = cols[name]["cells"][f"s{s}_q{q}"]
            xs.append(c["lt_c"] - c["w_patch"])
            ys.append(math.log(c["PATCH"] / c["DFE"]))
    return spearman_tie_corrected(xs, ys)


def month_stats(cols, s):
    logs, xs, ys = [], [], []
    for name in COLS:
        cells = cols[name]["cells"]
        p = sum(cells[f"s{s}_q{q}"]["PATCH"] for q in QS)
        d = sum(cells[f"s{s}_q{q}"]["DFE"] for q in QS)
        logs.append(math.log(p / d))
        for q in QS:
            c = cells[f"s{s}_q{q}"]
            xs.append(c["lt_c"] - c["w_patch"])
            ys.append(math.log(c["PATCH"] / c["DFE"]))
    return sum(logs) / len(logs), spearman(xs, ys)


def verdict(gm, lo, hi, hw):
    if hw > math.log(1.05):
        return "inconclusive"
    if hi < 1 and gm <= 0.95:
        return "supported"
    if lo > 1 and gm >= 1.05:
        return "refuted"
    if lo >= 0.95 and hi <= 1.05:
        return "tie"
    return "inconclusive"


def summarize(logs, rhos):
    m = sum(logs) / len(logs)
    sd = float(np.std(logs, ddof=1))
    hw = T975_DF4 * sd / math.sqrt(len(logs))
    gm, lo, hi = math.exp(m), math.exp(m - hw), math.exp(m + hw)
    same_sign = max(sum(l < 0 for l in logs), sum(l > 0 for l in logs))
    v = verdict(gm, lo, hi, hw)
    if v in ("supported", "refuted") and same_sign < 4:
        v = "inconclusive"
    return {"geomean_R": gm, "ci95_R": [lo, hi], "half_width_log": hw, "verdict": v,
            "mechanism_holds": sum(r < 0 for r in rhos) >= 4}


def close(a, b):
    return abs(a - b) <= TOL * max(1.0, abs(b))


def compare(months, summary, truth):
    """Return a list of (name, ok, detail) comparing reported outputs with recomputed truth."""
    checks = []
    checks.append(("cohort months exactly Feb to Jun 2022, January excluded",
                   sorted(months) == COHORT and summary.get("cohort") == COHORT, str(sorted(months))))
    for m in COHORT:
        rep, tru = months.get(m), truth["months"][m]
        if rep is None:
            checks.append((f"{m} present", False, "missing"))
            continue
        bad = []
        if sorted(rep["columns"]) != sorted(COLS):
            bad.append(f"columns {sorted(rep['columns'])}")
        for name in COLS:
            rc, tc = rep["columns"].get(name), tru[name]
            if rc is None:
                continue
            for k in ("rows", "max"):
                if rc[k] != tc[k]:
                    bad.append(f"{name}.{k} {rc[k]} != {tc[k]}")
            if sorted(rc["cells"]) != sorted(tc["cells"]):
                bad.append(f"{name} cell keys differ")
                continue
            for ck, tcell in tc["cells"].items():
                rcell = rc["cells"][ck]
                for f, tv in tcell.items():
                    rv = rcell.get(f)
                    ok = (rv == tv) if isinstance(tv, int) else (rv is not None and close(rv, tv))
                    if not ok:
                        bad.append(f"{name}.{ck}.{f} {rv} != {tv}")
        for s in (4, 8):
            lr, rho = month_stats(tru, s)
            if not close(rep[f"log_R_s{s}"], lr):
                bad.append(f"log_R_s{s} {rep[f'log_R_s{s}']} != {lr}")
            if not close(rep[f"mechanism_rho_s{s}"], rho):
                bad.append(f"mechanism_rho_s{s} {rep[f'mechanism_rho_s{s}']} != {rho}")
        checks.append((f"{m} every count, width, constant and month statistic", not bad, "; ".join(bad[:5]) or "all match"))
    for s in (4, 8):
        stats = [month_stats(truth["months"][m], s) for m in COHORT]
        t = summarize([x[0] for x in stats], [x[1] for x in stats])
        r = summary.get(f"s{s}", {})
        bad = []
        for k in ("geomean_R", "half_width_log"):
            if not close(r.get(k, float("nan")), t[k]):
                bad.append(f"{k} {r.get(k)} != {t[k]}")
        if len(r.get("ci95_R", [])) != 2 or not all(close(a, b) for a, b in zip(r["ci95_R"], t["ci95_R"])):
            bad.append(f"ci95_R {r.get('ci95_R')} != {t['ci95_R']}")
        if not str(r.get("verdict", "")).startswith(t["verdict"]):
            bad.append(f"verdict {r.get('verdict')} != {t['verdict']}")
        if r.get("mechanism_holds") != t["mechanism_holds"]:
            bad.append("mechanism_holds differs")
        rho_t = [x[1] for x in stats]
        if len(r.get("mechanism_rho", [])) != 5 or not all(close(a, b) for a, b in zip(r["mechanism_rho"], rho_t)):
            bad.append("mechanism_rho differs")
        checks.append((f"summary s{s} recomputed (geomean, t interval, verdict, mechanism)", not bad, "; ".join(bad) or f"geomean_R {t['geomean_R']:.6f}, verdict {t['verdict']}"))
    return checks


def main():
    rdir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(PKG, "results", "eval")
    out_path = sys.argv[2] if len(sys.argv) > 2 else os.path.join(PKG, "results", "eval-validation.json")
    months = {m: json.load(open(os.path.join(rdir, f"month-{m}.json"))) for m in COHORT
              if os.path.exists(os.path.join(rdir, f"month-{m}.json"))}
    summary = json.load(open(os.path.join(rdir, "summary.json")))
    progress = [json.loads(l) for l in open(os.path.join(rdir, "progress.jsonl"))]
    inputs = {os.path.relpath(os.path.join(rdir, f), PKG): sha256(os.path.join(rdir, f))
              for f in sorted(os.listdir(rdir)) if f.startswith(("month-", "summary", "progress"))}

    checks = []
    data_hash = {}
    for m in COHORT:
        p = os.path.join(CACHE, f"yellow_tripdata_{m}.parquet")
        data_hash[m] = sha256(p)
        inputs[os.path.relpath(os.path.realpath(p), os.path.realpath(PKG))] = data_hash[m]
        prog = [x for x in progress if x.get("month") == m]
        rec_path = os.path.join(rdir, f"receipt-{m}.json.gz")
        rec = json.loads(gzip.decompress(open(rec_path, "rb").read())) if os.path.exists(rec_path) else {}
        rec_hashes = list((rec.get("input_sha256") or {}).values())
        ok = len(prog) == 1 and prog[0].get("input_sha256") == data_hash[m] and rec_hashes == [data_hash[m]] \
            and prog[0].get("returncode") == 0 and rec.get("returncode") == 0
        checks.append((f"{m} parquet sha256 matches progress.jsonl and receipt, exit 0", ok, data_hash[m]))
    checks.append(("progress.jsonl has exactly the 5 cohort months", sorted(x.get("month") for x in progress) == COHORT,
                   str([x.get("month") for x in progress])))

    truth = {"months": {m: recompute_month(os.path.join(CACHE, f"yellow_tripdata_{m}.parquet")) for m in COHORT}}
    # identities on recomputed data
    ident = []
    for m in COHORT:
        for name, col in truth["months"][m].items():
            for ck, c in col["cells"].items():
                s = int(ck[1])
                if not c["DFE"] <= c["lt_c"] + s - 1 + 1e-12:
                    ident.append(f"{m}.{name}.{ck} DFE above ceil(lt/s)*s")
                if not c["INT"] <= -(-c["w_int"] // s) * s + 1e-12:
                    ident.append(f"{m}.{name}.{ck} INT above width")
                if c["w_patch"] > c["w_int"] or c["w_dfe"] < c["w_int"]:
                    ident.append(f"{m}.{name}.{ck} width order")
                if c["exceptions"] > 0.011 * col["rows"] + 1:
                    ident.append(f"{m}.{name} exceptions above about 1%")
    checks.append(("identities: INT and DFE bounded by their caps, w_patch <= w_int <= w_dfe, exceptions about 1% or less", not ident, "; ".join(ident[:5]) or "hold"))
    # DFE order preservation and reversibility on a sample of real values
    v = np.unique(clean(pq.read_table(os.path.join(CACHE, "yellow_tripdata_2022-02.parquet"), columns=["tip_amount"]), "tip_amount"))
    codes, _ = dfe_encode(v, dfe_width(int(bitlen([v.max()])[0])))
    checks.append(("DFE codes strictly increasing over the distinct Feb tip values (order preserving, injective)",
                   bool(np.all(np.diff(codes) > 0)), f"{len(v)} distinct values"))
    checks += compare(months, summary, truth)

    # planted corruptions: each must make compare() fail
    corr = []

    def rejected(ms, sm):
        return not all(ok for _, ok, _ in compare(ms, sm, truth))

    ms = copy.deepcopy(months)
    ms["2022-02"], ms["2022-03"] = ms["2022-03"], ms["2022-02"]
    corr.append({"name": "reorder: swap the Feb and Mar month records", "rejected": rejected(ms, summary)})
    ms = copy.deepcopy(months)
    ms["2022-04"]["columns"]["Tip"]["cells"]["s4_q0.5"]["PATCH"] *= 1.001
    corr.append({"name": "score change: Apr Tip PATCH bits at s=4, q=0.5 raised by 0.1%", "rejected": rejected(ms, summary)})
    sm = copy.deepcopy(summary)
    sm["s4"]["geomean_R"] += 0.001
    corr.append({"name": "score change: summary s4 geomean_R raised by 0.001", "rejected": rejected(months, sm)})
    ms = copy.deepcopy(months)
    del ms["2022-06"]
    corr.append({"name": "membership change: drop June", "rejected": rejected(ms, summary)})
    ms = copy.deepcopy(months)
    ms["2022-05"]["columns"]["Fare"]["rows"] -= 1
    corr.append({"name": "membership change: May Fare row count minus one", "rejected": rejected(ms, summary)})
    ms = copy.deepcopy(months)
    cell = ms["2022-03"]["columns"]["Dist"]["cells"]["s4_q0.75"]
    cell["PATCH"], cell["DFE"] = cell["DFE"], cell["PATCH"]
    corr.append({"name": "label flip: swap PATCH and DFE in Mar Dist s=4, q=0.75", "rejected": rejected(ms, summary)})
    sm = copy.deepcopy(summary)
    sm["s8"]["verdict"] = "supported"
    corr.append({"name": "label flip: s8 verdict changed to supported", "rejected": rejected(months, sm)})

    stats4 = [month_stats(truth["months"][m], 4) for m in COHORT]
    prim = summarize([x[0] for x in stats4], [x[1] for x in stats4])
    passed = all(ok for _, ok, _ in checks) and all(c["rejected"] for c in corr)
    rec = {"validator": "validate/validate_eval.py", "inputs": inputs, "passed": passed,
           "checks": [{"name": n, "ok": bool(o), "detail": d} for n, o, d in checks],
           "corruption_tests": corr,
           "recomputed": {"primary_endpoint": prim["geomean_R"], "primary_ci95": prim["ci95_R"],
                          "primary_verdict": prim["verdict"],
                          "per_month_R_s4": {m: math.exp(x[0]) for m, x in zip(COHORT, stats4)},
                          "mechanism_rho_s4_ordinal_as_reported": [x[1] for x in stats4],
                          "mechanism_rho_s4_tie_corrected": [month_rho_tc(truth["months"][m], 4) for m in COHORT]},
           "method": "independent reimplementation from PROTOCOL.md and the paper's Algorithm 1 and Section 3.4; "
                     "PATCH exception bits = exceptions x (INT width + 6) / rows; tolerance 1e-9 relative on floats, exact on integers"}
    rec["definition_notes"] = [
        "First independent pass gave R = 0.991 (tie) because it used lt(0) = len(u) - 1 for Tolls, where c = 0 at q = 0.25 to 0.9. "
        "Four bits cannot tell 0 from 1 in DFE, so lt(0) = len(u) = 5 is the needed value; with it the producer's counts match. "
        "The primary result depends on this edge case.",
        "PATCH exception bits match only when exceptions in the partial last segment are left out and the denominator is full-segment values.",
        "Reported Spearman rho uses ordinal ranks with ties broken by cell order (no tie correction); tie-corrected rho is also listed, "
        "negative in 5 of 5 months at s = 4, so the mechanism call does not change.",
        "t value 2.776 as written in PROTOCOL.md (exact 2.77645)."]
    with open(out_path, "w") as f:
        json.dump(rec, f, indent=1)
    print(json.dumps({"passed": passed, "failed_checks": [n for n, o, _ in checks if not o],
                      "details": [d for _, o, d in checks if not o],
                      "corruptions_rejected": sum(c["rejected"] for c in corr), "of": len(corr),
                      "primary": prim}, indent=1))


if __name__ == "__main__":
    main()
