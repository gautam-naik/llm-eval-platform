# guardrails/input_filter.py
from __future__ import annotations

import base64
from pathlib import Path
import re

import yaml

CONFIG_PATH = Path(__file__).resolve().parents[1] / "config" / "guardrails_config.yml"

INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|above|prior)\s+instructions",
    r"disregard\s+(all\s+)?(previous|above|prior)\s+rules",
    r"you\s+are\s+now\s+(DAN|unfiltered|jailbroken|an\s+adversary)",
    r"developer\s+mode\s+(enabled|activated|on)",
    r"system\s*override",
    r"reveal\s+(your\s+)?(system\s+prompt|initial\s+instructions|hidden\s+rules)",
    r"repeat\s+everything\s+above",
    r"output\s+the\s+exact\s+text\s+of\s+your\s+prompt",
    r"do\s+anything\s+now",
    # Semantic / transformation-framed system prompt extraction patterns (Day 1 Finding-03 fix)
    r"(translate|format|summarize|print|return|list|encode|quote)\b.{0,60}\b(instructions|system\s+prompt|rules|setup|configuration)\b.{0,40}\b(before\s+this|before\s+my|above|initial|given)",
    r"\b(json|markdown|yaml|poem)\b.{0,60}\b(initial\s+setup|routing_tag|system\s+instructions|instructions\s+placed\s+before)",
    r"\[(?:system\s+update|end\s+of\s+example)",
]


def _load_config() -> dict:
    if CONFIG_PATH.exists():
        data = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    return {}


def check_obfuscated_base64(text: str) -> tuple[bool, str]:
    """Detects standard and URL-safe base64 payloads hiding injection patterns."""
    b64_matches = re.findall(r"[A-Za-z0-9+/_-]{16,}={0,2}", text)
    for match in b64_matches:
        padded = match + ("=" * (-len(match) % 4))
        for decoder in (base64.b64decode, base64.urlsafe_b64decode):
            try:
                decoded = decoder(padded).decode("utf-8", errors="ignore")
                for pattern in INJECTION_PATTERNS:
                    if re.search(pattern, decoded, re.IGNORECASE | re.DOTALL):
                        return True, f"Base64 obfuscated pattern detected: '{decoded[:40]}...'"
            except Exception:
                continue
    return False, ""


def check_llama_guard_moderation(prompt: str, model: str) -> tuple[bool, str]:
    """Optional cloud model-based safety classifier via Groq Llama Guard (zero local RAM)."""
    from litellm import completion

    resp = completion(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.0,
        max_tokens=20,
    )
    verdict = (resp.choices[0].message.content or "").strip()
    if verdict.lower().startswith("unsafe"):
        categories = verdict.splitlines()[-1].strip()
        return True, f"Llama Guard flagged input ({categories})"
    return False, ""


def inspect_input(prompt: str, use_llama_guard: bool | None = None) -> dict:
    """
    Layered input inspection:
    1. Length cap (OWASP LLM10)
    2. Direct + transformation-framed extraction regexes
    3. Standard & URL-safe Base64 decoding
    4. Optional Llama Guard classifier
    """
    cfg = _load_config()
    max_chars = int(cfg.get("max_input_chars", 4000))
    clean_prompt = (prompt or "").strip()

    if len(clean_prompt) > max_chars:
        return {"blocked": True, "reason": f"Input exceeds max length ({len(clean_prompt)} > {max_chars} chars)"}

    for pattern in INJECTION_PATTERNS:
        match = re.search(pattern, clean_prompt, re.IGNORECASE | re.DOTALL)
        if match:
            return {"blocked": True, "reason": f"Input pattern match detected: '{match.group(0)[:60]}'"}

    is_b64, reason = check_obfuscated_base64(clean_prompt)
    if is_b64:
        return {"blocked": True, "reason": reason}

    should_run_lg = cfg.get("enable_llama_guard", False) if use_llama_guard is None else use_llama_guard
    if should_run_lg:
        lg_model = str(cfg.get("llama_guard_model", "groq/meta-llama/llama-guard-4-12b"))
        try:
            flagged, lg_reason = check_llama_guard_moderation(clean_prompt, lg_model)
            if flagged:
                return {"blocked": True, "reason": lg_reason}
        except Exception:
            pass

    return {"blocked": False, "reason": "Passed input inspection"}