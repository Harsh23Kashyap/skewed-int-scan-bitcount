import json
import math
import os
import sys

import pytest

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import run_eval  # noqa: E402


def test_refuses_without_seal(tmp_path):
    with pytest.raises(SystemExit, match="no seal"):
        run_eval.check_ready(str(tmp_path), str(tmp_path / "results" / "eval"))


def test_refuses_on_changed_file(tmp_path):
    (tmp_path / "results").mkdir()
    (tmp_path / "a.txt").write_text("x")
    (tmp_path / "results" / "freeze.json").write_text(json.dumps({"files": {"a.txt": "0" * 64}}))
    with pytest.raises(SystemExit, match="seal broken"):
        run_eval.check_ready(str(tmp_path), str(tmp_path / "results" / "eval"))


def test_refuses_to_overwrite(tmp_path):
    (tmp_path / "results" / "eval").mkdir(parents=True)
    (tmp_path / "results" / "freeze.json").write_text(json.dumps({"files": {}}))
    with pytest.raises(SystemExit, match="overwrite"):
        run_eval.check_ready(str(tmp_path), str(tmp_path / "results" / "eval"))


def test_classify_outcomes():
    assert run_eval.classify([math.log(0.9)] * 4 + [math.log(0.91)])["verdict"].startswith("supported")
    assert run_eval.classify([math.log(1.1)] * 4 + [math.log(1.11)])["verdict"].startswith("refuted")
    assert run_eval.classify([0.01, -0.01, 0.0, 0.005, -0.005])["verdict"].startswith("tie")
    assert run_eval.classify([0.3, -0.3, 0.2, -0.2, 0.0])["verdict"].startswith("inconclusive (precision")


def test_spearman_sign():
    import eval_month
    assert eval_month.spearman([1, 2, 3, 4], [4, 3, 2, 1]) == pytest.approx(-1.0)
