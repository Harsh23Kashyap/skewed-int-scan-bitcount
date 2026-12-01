"""Sealed evaluation runner: February to June 2022. Refuses to start if the seal is broken or results exist."""
import json
import math
import os
import sys
import time
import urllib.request

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "..", "..", "toolkit"))
from prt import integrity  # noqa: E402

COHORT = ["2022-02", "2022-03", "2022-04", "2022-05", "2022-06"]
URL = "https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_{}.parquet"
CACHE = os.path.join(PKG, "..", "..", "cache", "datasets", "nyc-tlc-yellow-2022")
T95_DF4 = 2.776
TIE = math.log(1.05)


def check_ready(pkg, run_dir):
    if not os.path.exists(os.path.join(pkg, "results", "freeze.json")):
        raise SystemExit("no seal: results/freeze.json missing")
    changed = integrity.check_seal(pkg)
    if changed:
        raise SystemExit("seal broken: " + ", ".join(changed))
    if os.path.exists(run_dir):
        raise SystemExit(f"refusing to overwrite {run_dir}")


def classify(logs):
    m = float(np.mean(logs))
    half = T95_DF4 * float(np.std(logs, ddof=1)) / math.sqrt(len(logs))
    lo, hi = m - half, m + half
    if half > TIE:
        verdict = "inconclusive (precision floor missed)"
    elif hi < 0 and m <= -TIE:
        verdict = "supported (patched INT reads fewer bits)"
    elif lo > 0 and m >= TIE:
        verdict = "refuted (DFE reads fewer bits)"
    elif lo >= -TIE and hi <= TIE:
        verdict = "tie (within 5%)"
    else:
        verdict = "inconclusive"
    return {"geomean_R": math.exp(m), "ci95_R": [math.exp(lo), math.exp(hi)], "half_width_log": half, "verdict": verdict}


def main():
    run_dir = os.path.join(PKG, "results", "eval")
    check_ready(PKG, run_dir)
    os.makedirs(run_dir)
    os.makedirs(CACHE, exist_ok=True)
    progress = os.path.join(run_dir, "progress.jsonl")
    py = sys.executable
    for month in COHORT:
        path = os.path.join(CACHE, f"yellow_tripdata_{month}.parquet")
        if not os.path.exists(path):
            urllib.request.urlretrieve(URL.format(month), path)
        dest = os.path.join(run_dir, f"month-{month}.json")
        rec = integrity.run_with_receipt([py, os.path.join(PKG, "scripts", "eval_month.py"), path, dest],
                                         os.path.join(run_dir, f"receipt-{month}.json.gz"), timeout=1800, inputs=[path])
        integrity.append_progress(progress, {"month": month, "returncode": rec["returncode"], "seconds": rec["seconds"],
                                             "input_sha256": rec["input_sha256"][path], "at": time.strftime("%Y-%m-%dT%H:%M:%S")})
        if rec["returncode"] != 0:
            raise SystemExit(f"month {month} failed; see receipt")
    months = [json.load(open(os.path.join(run_dir, f"month-{m}.json"))) for m in COHORT]
    summary = {"cohort": COHORT}
    for s in (4, 8):
        summary[f"s{s}"] = classify([m[f"log_R_s{s}"] for m in months])
        rhos = [m[f"mechanism_rho_s{s}"] for m in months]
        summary[f"s{s}"]["mechanism_rho"] = rhos
        summary[f"s{s}"]["mechanism_holds"] = sum(r < 0 for r in rhos) >= 4
    with integrity.open_new(os.path.join(run_dir, "summary.json")) as f:
        json.dump(summary, f, indent=1)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
