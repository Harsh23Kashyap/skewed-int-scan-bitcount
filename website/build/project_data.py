"""Write public/data.json from validated results only. Fails if a validation did not pass or its input hash changed."""
import hashlib
import json
import os

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(os.path.dirname(__file__), "..", "public", "data.json")
MONTHS = ["2022-02", "2022-03", "2022-04", "2022-05", "2022-06"]
CELL_KEYS = ("c", "w_int", "w_dfe", "w_patch", "lt_c", "exceptions", "INT", "DFE", "PATCH")


def sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def load(rel):
    with open(os.path.join(PKG, rel)) as f:
        return json.load(f)


def cases():
    """One record per month, column, stratum width and quantile, copied from the validated month files."""
    out = []
    for month in MONTHS:
        rec = load(f"results/eval/month-{month}.json")
        for col, body in rec["columns"].items():
            for key, cell in body["cells"].items():
                s, q = key.split("_q")
                out.append({"month": month, "column": col, "s": int(s[1:]), "q": q, "rows": body["rows"],
                            **{k: cell[k] for k in CELL_KEYS}})
    return out


def main():
    validations = [f for f in os.listdir(os.path.join(PKG, "results")) if f.endswith("-validation.json")]
    assert validations, "no validation results"
    for name in validations:
        rec = load(os.path.join("results", name))
        assert rec["passed"] is True, f"{name} did not pass"
        for rel, digest in rec["inputs"].items():
            assert sha256(os.path.join(PKG, rel)) == digest, f"{rel} changed after {name}"
    claims = load("claims.json")["claims"]
    data = {"schema": 1, "package_version": "1.0.0",
            "claims": [{k: c[k] for k in ("id", "text", "label", "display_values")} for c in claims],
            "cases": cases()}
    body = json.dumps(data, sort_keys=True)
    data["data_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, indent=1)
    print("wrote", os.path.relpath(OUT, PKG), len(data["cases"]), "cases")


if __name__ == "__main__":
    main()
