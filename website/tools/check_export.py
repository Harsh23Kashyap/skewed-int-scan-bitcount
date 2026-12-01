"""Accept a case export from the site only if it ties back to the bundled data and the claims.

Usage: python3 website/tools/check_export.py <export.json>
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, "..", ".."))
KEYS = ("month", "column", "s", "q", "rows", "c", "w_int", "w_dfe", "w_patch", "lt_c", "exceptions", "INT", "DFE", "PATCH")


def main(path):
    exp = json.load(open(path))
    data_path = os.path.join(HERE, "..", "public", "data.json")
    data = json.load(open(data_path))
    claims = {c["id"] for c in json.load(open(os.path.join(PKG, "claims.json")))["claims"]}
    problems = []
    body = {k: v for k, v in data.items() if k != "data_sha256"}
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != data["data_sha256"]:
        problems.append("bundled data.json does not match its own data_sha256")
    if exp.get("schema") != 1:
        problems.append("schema is not 1")
    if exp.get("data_sha256") != data["data_sha256"]:
        problems.append("export data_sha256 does not match the bundled data")
    if exp.get("package_version") != data["package_version"]:
        problems.append("package_version differs")
    ids = exp.get("claim_ids") or []
    if not ids or any(i not in claims for i in ids):
        problems.append(f"claim_ids missing or unknown: {ids}")
    known = {tuple(c[k] for k in KEYS[:4]): c for c in data["cases"]}
    rows = exp.get("cases") or []
    if not rows:
        problems.append("export has no cases")
    for row in rows:
        src = known.get(tuple(row.get(k) for k in KEYS[:4]))
        if src is None:
            problems.append(f"case {[row.get(k) for k in KEYS[:4]]} is not in the data")
            continue
        if any(row.get(k) != src[k] for k in KEYS):
            problems.append(f"case {[row.get(k) for k in KEYS[:4]]} values differ from the data")
        if abs(row.get("ratio_patch_over_dfe", -1) - src["PATCH"] / src["DFE"]) > 1e-9:
            problems.append(f"case {[row.get(k) for k in KEYS[:4]]} ratio does not equal PATCH / DFE")
    for p in problems:
        print("FAIL", p)
    print("export check", "FAIL" if problems else "PASS", f"({len(rows)} cases)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
