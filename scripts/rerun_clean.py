"""Clean rerun of the sealed evaluation into results/rerun/, compared exactly with results/eval/.

Same locked venv, bytecode off (-B, PYTHONDONTWRITEBYTECODE=1, empty PYTHONPYCACHEPREFIX so no stored .pyc is read),
same cached Parquet files (sha256 checked against the first run). Writes results/rerun.json.
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(PKG, "..", "..", "cache", "datasets", "nyc-tlc-yellow-2022")
COHORT = ["2022-02", "2022-03", "2022-04", "2022-05", "2022-06"]
FIRST = os.path.join(PKG, "results", "eval")
NEW = os.path.join(PKG, "results", "rerun")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def diff(a, b, path, out):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            diff(a.get(k), b.get(k), f"{path}.{k}", out)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            diff(x, y, f"{path}[{i}]", out)
    elif a != b:
        out.append({"field": path, "first": a, "rerun": b})


def main():
    if os.path.exists(NEW):
        raise SystemExit(f"refusing to overwrite {NEW}")
    os.makedirs(NEW)
    first_hash = {json.loads(l)["month"]: json.loads(l)["input_sha256"] for l in open(os.path.join(FIRST, "progress.jsonl"))}
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONPYCACHEPREFIX"] = tempfile.mkdtemp(prefix="rerun-pyc-")
    py = sys.executable
    cmds, differences, compared = [], [], []
    for m in COHORT:
        src = os.path.join(CACHE, f"yellow_tripdata_{m}.parquet")
        h = sha(src)
        if h != first_hash[m]:
            differences.append({"field": f"input {m} sha256", "first": first_hash[m], "rerun": h})
        dest = os.path.join(NEW, f"month-{m}.json")
        cmd = [py, "-B", os.path.join(PKG, "scripts", "eval_month.py"), src, dest]
        cmds.append(" ".join(cmd))
        r = subprocess.run(cmd, env=env, capture_output=True, text=True)
        if r.returncode != 0:
            differences.append({"field": f"{m} exit code", "first": 0, "rerun": r.returncode, "stderr": r.stderr[-500:]})
            continue
        diff(json.load(open(os.path.join(FIRST, f"month-{m}.json"))), json.load(open(dest)), f"month-{m}", differences)
        compared.append(f"results/eval/month-{m}.json (every field)")
    # summary step: the sealed runner's classify(), run in a bytecode-off child on the rerun month files
    code = ("import json,sys,os;sys.path.insert(0,os.path.join(sys.argv[1],'scripts'));import run_eval as R;"
            "ms=[json.load(open(os.path.join(sys.argv[2],f'month-{m}.json'))) for m in R.COHORT];s={'cohort':R.COHORT}\n"
            "for k in (4,8):\n s[f's{k}']=R.classify([m[f'log_R_s{k}'] for m in ms]);rh=[m[f'mechanism_rho_s{k}'] for m in ms]\n"
            " s[f's{k}']['mechanism_rho']=rh;s[f's{k}']['mechanism_holds']=sum(r<0 for r in rh)>=4\n"
            "json.dump(s,open(os.path.join(sys.argv[2],'summary.json'),'x'),indent=1)")
    cmd = [py, "-B", "-c", code, PKG, NEW]
    cmds.append(f"{py} -B -c <summary step using scripts/run_eval.py classify()> {PKG} {NEW}")
    r = subprocess.run(cmd, env=env, capture_output=True, text=True)
    if r.returncode != 0:
        differences.append({"field": "summary step exit code", "first": 0, "rerun": r.returncode, "stderr": r.stderr[-500:]})
    else:
        diff(json.load(open(os.path.join(FIRST, "summary.json"))), json.load(open(os.path.join(NEW, "summary.json"))), "summary", differences)
        compared.append("results/eval/summary.json (every field)")
    rec = {"label": "clean rerun",
           "environment": "same locked venv (environment/uv.lock, CPython 3.13.14), no new build; python -B, "
                          "PYTHONDONTWRITEBYTECODE=1, empty PYTHONPYCACHEPREFIX, other PYTHON* variables cleared",
           "commands": cmds, "output_dir": "results/rerun", "compared": compared,
           "excluded_fields": ["receipt timings and timestamps (progress.jsonl seconds, at)"],
           "tolerances": {"all fields": "exact equality (PROTOCOL.md, Rerun tolerance)"},
           "inputs_sha256": first_hash, "matched": not differences, "differences": differences[:50]}
    with open(os.path.join(PKG, "results", "rerun.json"), "x") as f:
        json.dump(rec, f, indent=1)
    print(json.dumps({"matched": rec["matched"], "n_differences": len(differences), "compared": len(compared)}))


if __name__ == "__main__":
    main()
