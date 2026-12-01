"""Count (month, column, quantile) cells at s = 4 where DFE reads fewer bits per value than INT."""
import json
import sys
from pathlib import Path

pkg = Path(sys.argv[1])
cells = []
for month in range(2, 7):
    data = json.loads((pkg / f"results/eval/month-2022-0{month}.json").read_text())
    for col, entry in data["columns"].items():
        for key, cell in entry["cells"].items():
            if key.startswith("s4_"):
                cells.append({"month": f"2022-0{month}", "column": col, "cell": key,
                              "dfe_below_int": cell["DFE"] < cell["INT"]})
out = {"source": "results/eval/month-2022-0N.json", "stratum": 4, "cells": len(cells),
       "dfe_below_int": sum(c["dfe_below_int"] for c in cells),
       "exceptions": [c for c in cells if not c["dfe_below_int"]]}
(pkg / "results/control-count.json").write_text(json.dumps(out, indent=1) + "\n")
print(out["dfe_below_int"], "of", out["cells"], out["exceptions"])
