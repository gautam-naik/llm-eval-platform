# ci/regression_check.py
import os
import sys
import pandas as pd

from config.settings import REGRESSION_TOLERANCE
from storage.supabase_client import client, is_supabase_configured

PAGE_SIZE = 1000


def fetch_all_eval_results(sb_client) -> list[dict]:
    """Paginates Supabase/PostgREST in 1000-row pages to prevent silent truncation (BUG-05)."""
    rows: list[dict] = []
    offset = 0
    while True:
        res = (
            sb_client.table("eval_results")
            .select("id,eval_version,judge_faithfulness,bertscore_f1")
            .order("id", desc=False)
            .range(offset, offset + PAGE_SIZE - 1)
            .execute()
        )
        batch = res.data or []
        rows.extend(batch)
        if len(batch) < PAGE_SIZE:
            break
        offset += PAGE_SIZE
    return rows


def validate_score_bounds(df: pd.DataFrame) -> list[str]:
    """Fails CI if out-of-range judge scores (e.g., 10/5 overflow) exist in the dataset."""
    invalid = df[~df["judge_faithfulness"].between(1, 5)]
    if not invalid.empty:
        bad_vals = invalid["judge_faithfulness"].tolist()[:5]
        return [f"Out-of-bounds judge_faithfulness values detected (expected 1..5): {bad_vals}"]
    return []


def select_versions(versions: list[str], pinned_baseline: str | None = None) -> tuple[str, str]:
    """Prefers an explicit pinned BASELINE_EVAL_VERSION when configured."""
    current_version = versions[-1]
    if pinned_baseline and pinned_baseline in versions and pinned_baseline != current_version:
        return pinned_baseline, current_version
    return versions[-2], current_version


def run_regression_check() -> int:
    print("RUNNING HARDENED LLM QUALITY & INTEGRITY REGRESSION CHECK...")
    print("=" * 65)

    if not is_supabase_configured() or client is None:
        print("Supabase credentials unavailable; skipping database-backed gate.")
        return 0

    try:
        data = fetch_all_eval_results(client)
    except Exception as exc:
        print(f"Failed to fetch evaluation results from Supabase: {exc}", file=sys.stderr)
        return 1

    if not data or len(data) < 2:
        print("Not enough evaluation rows to compare; passing initial setup.")
        return 0

    df = pd.DataFrame(data)
    required_columns = {"id", "eval_version", "judge_faithfulness", "bertscore_f1"}
    missing_columns = required_columns.difference(df.columns)
    if missing_columns:
        print("Missing required columns: " + ", ".join(sorted(missing_columns)), file=sys.stderr)
        return 1

    df["id"] = pd.to_numeric(df["id"], errors="coerce")
    df["judge_faithfulness"] = pd.to_numeric(df["judge_faithfulness"], errors="coerce")
    df = df.dropna(subset=["id", "judge_faithfulness"]).sort_values("id")

    integrity_errors = validate_score_bounds(df)
    if integrity_errors:
        for err in integrity_errors:
            print(f"INTEGRITY FAILURE: {err}", file=sys.stderr)
        return 1

    versions = list(df["eval_version"].dropna().unique())
    if len(versions) < 2:
        print("Only one evaluation version found; setting initial baseline.")
        return 0

    pinned = os.getenv("BASELINE_EVAL_VERSION", "").strip() or None
    baseline_version, current_version = select_versions(versions, pinned_baseline=pinned)
    print(f"Comparing Current [{current_version}] vs Baseline [{baseline_version}]")

    baseline_df = df[df["eval_version"] == baseline_version]
    current_df = df[df["eval_version"] == current_version]
    b_faith = baseline_df["judge_faithfulness"].mean()
    c_faith = current_df["judge_faithfulness"].mean()
    b_bert = baseline_df["bertscore_f1"].mean()
    c_bert = current_df["bertscore_f1"].mean()

    print(f"Faithfulness : Baseline = {b_faith:.2f} | Current = {c_faith:.2f}")
    print(f"BERTScore    : Baseline = {b_bert:.3f} | Current = {c_bert:.3f}")

    reasons = []
    if pd.notna(b_faith) and b_faith > 0 and pd.notna(c_faith):
        if (c_faith - b_faith) / b_faith < -REGRESSION_TOLERANCE:
            reasons.append(f"Faithfulness dropped by {abs((c_faith - b_faith) / b_faith) * 100:.1f}%")

    if pd.notna(b_bert) and b_bert > 0 and pd.notna(c_bert):
        if (c_bert - b_bert) / b_bert < -REGRESSION_TOLERANCE:
            reasons.append(f"BERTScore dropped by {abs((c_bert - b_bert) / b_bert) * 100:.1f}%")

    if reasons:
        print("QUALITY REGRESSION DETECTED! BUILD FAILED.")
        for reason in reasons:
            print(f" - {reason}")
        return 1

    print("QUALITY & INTEGRITY CHECKS PASSED.")
    return 0


if __name__ == "__main__":
    sys.exit(run_regression_check())