# validate

`validate_eval.py`: independent reimplementation (no import from src/) that recomputes every count from the Parquet files and checks the month and summary files, then tests 7 planted corruptions. Usage: `environment/.venv/bin/python validate/validate_eval.py [results_dir] [output_json]`. Default output is results/eval-validation.json, so pass a temporary path to avoid overwriting the first record.
