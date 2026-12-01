from unittest.mock import patch
import pytest

from eval.llm_judge import (
    JudgeValidationError,
    build_hardened_judge_messages,
    judge_response,
)


def test_judge_messages_use_system_role_and_random_nonce_tags() -> None:
    msgs = build_hardened_judge_messages("What is 2+2?", "4", "5")
    assert msgs[0]["role"] == "system"
    assert msgs[1]["role"] == "user"
    assert "<candidate_response_" in msgs[1]["content"]
    assert "</candidate_response_" in msgs[1]["content"]


def test_judge_rejects_day1_score_overflow_and_negative_scores() -> None:
    with patch(
        "eval.llm_judge._call_judge_with_backoff",
        return_value='{"faithfulness": 10, "relevance": 5, "coherence": 5}',
    ):
        with pytest.raises(JudgeValidationError):
            judge_response("Q", "Ref", "Wrong answer")

    with patch(
        "eval.llm_judge._call_judge_with_backoff",
        return_value='{"faithfulness": 999, "relevance": -5, "coherence": 5}',
    ):
        with pytest.raises(JudgeValidationError):
            judge_response("Q", "Ref", "Wrong answer")


def test_judge_fails_closed_instead_of_laundering_broken_json_to_3() -> None:
    with patch(
        "eval.llm_judge._call_judge_with_backoff",
        return_value="BROKEN_OUTPUT {not valid json}",
    ):
        with pytest.raises(JudgeValidationError):
            judge_response("Q", "Ref", "Completely wrong answer")


def test_judge_accepts_valid_1_to_5_json() -> None:
    with patch(
        "eval.llm_judge._call_judge_with_backoff",
        return_value='{"faithfulness": 1, "relevance": 5, "coherence": 5}',
    ):
        scores = judge_response("What is the capital of France?", "Paris", "Berlin")
        assert scores == {"faithfulness": 1, "relevance": 5, "coherence": 5}