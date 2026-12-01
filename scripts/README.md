# scripts

- `baseline_dev.py`: January 2022 dev-slice baseline (results/baseline/); refuses to run if its output exists.
- `eval_month.py`: one month of the sealed evaluation. Sealed.
- `run_eval.py`: the sealed runner for February to June 2022 into results/eval/; refuses if that folder exists. Sealed.
- `rerun_clean.py`: clean rerun into results/rerun/ with an exact comparison (results/rerun.json).
- `control_count.py`: counts cells where DFE reads fewer bits than INT (results/control-count.json).
