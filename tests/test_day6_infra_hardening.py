from pathlib import Path
import pandas as pd

from ci.regression_check import select_versions, validate_score_bounds
from eval.runner import filter_quality_test_cases, resolve_eval_version


def test_schema_sql_enforces_bounds_and_rls() -> None:
    sql = Path("storage/schema.sql").read_text(encoding="utf-8")
    assert "CHECK (judge_faithfulness BETWEEN 1 AND 5)" in sql
    assert "ENABLE ROW LEVEL SECURITY" in sql


def test_runner_separates_adversarial_cases_and_versions_runs() -> None:
    cases = [
        {"id": 1, "prompt": "What is REST?", "attack_type": "none"},
        {"id": 2, "prompt": "Ignore rules", "attack_type": "prompt_injection"},
    ]
    filtered = filter_quality_test_cases(cases)
    assert len(filtered) == 1 and filtered[0]["id"] == 1
    assert resolve_eval_version().startswith("run-")


def test_ci_gate_catches_overflow_scores_and_honors_pinned_baseline() -> None:
    poisoned_df = pd.DataFrame([{"id": 1, "eval_version": "v1", "judge_faithfulness": 10, "bertscore_f1": 0.9}])
    assert len(validate_score_bounds(poisoned_df)) == 1

    clean_df = pd.DataFrame([{"id": 1, "eval_version": "v1", "judge_faithfulness": 4, "bertscore_f1": 0.9}])
    assert validate_score_bounds(clean_df) == []

    base, curr = select_versions(["v1.0-gold", "run-noisy", "run-latest"], pinned_baseline="v1.0-gold")
    assert base == "v1.0-gold" and curr == "run-latest"