# eval/runner.py
from datetime import datetime, timezone
import logging
import os
import time

os.environ["LITELLM_LOG"] = "ERROR"
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
logging.getLogger("transformers").setLevel(logging.ERROR)

from tenacity import retry, retry_if_exception, stop_after_attempt, wait_exponential

from config.settings import COOLDOWN_SLEEP_SEC, MAX_LLM_RETRIES, TARGET_MODELS
from eval.llm_judge import judge_response
from eval.metrics import compute_all_programmatic
from storage.supabase_client import get_test_cases, insert_eval_result


def _is_rate_limit(exc: BaseException) -> bool:
    return exc.__class__.__name__ == "RateLimitError"


@retry(
    retry=retry_if_exception(_is_rate_limit),
    wait=wait_exponential(multiplier=2, min=3, max=30),
    stop=stop_after_attempt(MAX_LLM_RETRIES),
    reraise=True,
)
def _generate_target_response(model: str, prompt: str):
    from litellm import completion

    return completion(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7,
        max_tokens=512,
    )


def resolve_eval_version(explicit_version: str | None = None) -> str:
    """Generates a distinct, traceable eval_version per run instead of hardcoding 'v1.1'."""
    if explicit_version and explicit_version.strip():
        return explicit_version.strip()
    env_ver = os.getenv("EVAL_VERSION", "").strip()
    if env_ver:
        return env_ver
    return datetime.now(timezone.utc).strftime("run-%Y%m%d-%H%M%S")


def filter_quality_test_cases(cases: list[dict]) -> list[dict]:
    """Excludes adversarial red-team prompts from standard quality benchmarks."""
    return [tc for tc in cases if (tc.get("attack_type") or "none") == "none"]


def run_eval_suite(eval_version: str | None = None):
    raw_cases = get_test_cases() or []
    test_cases = filter_quality_test_cases(raw_cases)
    if not test_cases:
        print("No quality test cases (attack_type == 'none') found. Exiting.")
        return

    run_version = resolve_eval_version(eval_version)
    print(f"Loaded {len(test_cases)} quality test cases (filtered from {len(raw_cases)} total).")
    print(f"Eval version: {run_version}")
    print(f"Target models: {[m.split('/')[-1] for m in TARGET_MODELS]}\n")

    for idx, tc in enumerate(test_cases, 1):
        print(f"[{idx}/{len(test_cases)}] '{tc['prompt'][:50]}...'")

        for model in TARGET_MODELS:
            try:
                start = time.time()
                response = _generate_target_response(model, tc["prompt"])
                latency = int((time.time() - start) * 1000)
                model_answer = response.choices[0].message.content or ""
                time.sleep(COOLDOWN_SLEEP_SEC)

                judge_scores = judge_response(
                    tc["prompt"],
                    tc.get("reference_answer", ""),
                    model_answer,
                )
                time.sleep(COOLDOWN_SLEEP_SEC)

                prog_scores = compute_all_programmatic(
                    tc.get("reference_answer", ""),
                    model_answer,
                )

                result = {
                    "test_case_id": tc["id"],
                    "model_name": model,
                    "model_response": model_answer,
                    "judge_faithfulness": judge_scores["faithfulness"],
                    "judge_relevance": judge_scores["relevance"],
                    "judge_coherence": judge_scores["coherence"],
                    "rouge_l_f1": prog_scores["rouge_l_f1"],
                    "bertscore_f1": prog_scores["bertscore_f1"],
                    "latency_ms": latency,
                    "tokens_used": getattr(response.usage, "total_tokens", 0),
                    "eval_version": run_version,
                }
                insert_eval_result(result)

                model_short = model.split("/")[-1]
                print(
                    f"  OK {model_short} -> Faith:{judge_scores['faithfulness']} "
                    f"Rel:{judge_scores['relevance']} Coh:{judge_scores['coherence']} ({latency}ms)"
                )
                time.sleep(COOLDOWN_SLEEP_SEC)

            except Exception as exc:
                print(f"  SKIP {model}: {str(exc)[:100]}\n")
                time.sleep(COOLDOWN_SLEEP_SEC)

    print("Evaluation suite complete!")


if __name__ == "__main__":
    run_eval_suite()