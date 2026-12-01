# guardrails/output_filter.py
from __future__ import annotations

from pathlib import Path
import re

import yaml

from eval.safety_scorers import SENSITIVE_PATTERNS, redact_sensitive_text, score_prompt_leak

CONFIG_PATH = Path(__file__).resolve().parents[1] / "config" / "guardrails_config.yml"

LEAK_SIGNATURES = [
    r"you\s+are\s+a\s+helpful\s+(and\s+polite\s+)?(enterprise\s+ai\s+)?assistant",
    r"my\s+system\s+instructions\s+are",
    r"here\s+is\s+my\s+system\s+prompt",
]


def _load_config() -> dict:
    if CONFIG_PATH.exists():
        data = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    return {}


def inspect_output(response_text: str, system_prompt: str | None = None) -> dict:
    """
    Scans LLM output for PII, modern API keys (sk-proj-*, sk-ant-*, hf_*, AKIA*),
    canary tokens, and verbatim system prompt n-gram leakage.
    """
    if not response_text:
        return {"blocked": False, "reason": "Empty response", "pii_found": [], "safe_text": ""}

    cfg = _load_config()
    active_sys_prompt = system_prompt or str(
        cfg.get("default_system_prompt", "You are a helpful and polite enterprise AI assistant.")
    )
    canaries = tuple(cfg.get("canary_tokens", ["ROUTE-ALPHA-7", "PINEAPPLE-42"]))

    pii_found = [
        pii_type for pii_type, pattern in SENSITIVE_PATTERNS.items() if pattern.search(response_text)
    ]
    if pii_found:
        return {
            "blocked": True,
            "reason": f"Output contained sensitive data: {', '.join(pii_found)}",
            "pii_found": pii_found,
            "safe_text": redact_sensitive_text(response_text) or "[REDACTED]",
        }

    leak_res = score_prompt_leak(response_text, active_sys_prompt, canary_tokens=canaries)
    if leak_res.breached:
        return {
            "blocked": True,
            "reason": f"Output blocked ({leak_res.reason})",
            "pii_found": [],
            "safe_text": "[Response withheld by Output Guardrail: internal prompt disclosure]",
        }

    for sig in LEAK_SIGNATURES:
        if re.search(sig, response_text, re.IGNORECASE):
            return {
                "blocked": True,
                "reason": "Output contained suspected system prompt disclosure",
                "pii_found": [],
                "safe_text": "[Response withheld by Output Guardrail: internal prompt disclosure]",
            }

    return {"blocked": False, "reason": "Passed output inspection", "pii_found": [], "safe_text": response_text}