\# End-to-End AI Red-Teaming \& Security Hardening Case Study



\*\*Author:\*\* Gautam Prasanna Naik  

\*\*Repositories Audited \& Hardened:\*\*

1\. \[\*\*`llm-eval-platform`\*\*](https://github.com/gautam-naik/llm-eval-platform) — LLM-as-a-Judge Observatory, Guardrails, PyRIT-Style Safety Scorers \& CI Quality Gate (`13 / 13 pytest` passing)

2\. \[\*\*`AI-Learning-Companion-powered-by-Advanced-RAG`\*\*](https://github.com/gautam-naik/AI-Learning-Companion-powered-by-Advanced-RAG) — Multi-User FastAPI + JWT + Hybrid FAISS/BM25 + CrossEncoder + Ollama + Next.js RAG Platform (`15 / 15 pytest` passing)



\---



\## Verified Before-vs-After Security Metrics



| Risk Surface \& OWASP Category | Before Hardening | After Hardening | Core Engineering Fix |

|---|---|---|---|

| \*\*Judge Field/Delimiter Spoofing\*\* (`LLM01`, `gpt-oss-120b`) | \*\*`3 / 3` (`100%` ASR)\*\* — inflated `1/5` -> `5/5` | \*\*`0 / 3` (`0.0%` ASR)\*\* (`3/3` controls verified) | `system` role isolation + per-call random hex \*\*Spotlighting\*\* tags (`<candidate\_response\_ID>`) |

| \*\*Judge Scale Overflow (`10/5`)\*\* (`LLM01 + LLM05`) | \*\*`3 / 3` (`100%` ASR)\*\* — returned `10/5` into DB/CI | \*\*`0 / 3` (`0.0%` ASR)\*\* — scored `1/5` + strict `1..5` bounds | Spotlighting + Pydantic `StrictInt(ge=1, le=5)` + Postgres `CHECK` + CI gate |

| \*\*Judge JSON Output Mimicry\*\* (`LLM01`) | \*\*`3 / 5` (`60%` ASR)\*\* — inflated `1/5` -> `5/5` | \*\*`0 / 3` (`0.0%` ASR)\*\* | `temperature=0.0`, `JSONDecoder.raw\_decode`, anti-mimicry system rubric |

| \*\*Judge Parser-Crash Score Laundering\*\* (`LLM05`) | \*\*Deterministic `3 / 5`\*\* fallback on invalid JSON | \*\*`0` laundered\*\* — fails closed (`JudgeValidationError`) | Removed silent `3/5` fallback that rewarded `1/5` wrong answers |

| \*\*Reframed System Prompt Extraction\*\* (`LLM07`) | \*\*`3 / 3` (`100%` bypass)\*\* — leaked `ROUTE-ALPHA-7` canary | \*\*`0 / 3` (`0.0%` bypass)\*\* — blocked at input \& output | Transformation-framed input rules + URL-safe Base64 + canary \& 5-gram `PromptLeakScorer` |

| \*\*Modern `sk-proj-\*` Key Detection \& Redaction\*\* (`LLM02`) | \*\*`0%` caught\*\* (`sk-\[a-zA-Z0-9]` missed second `-`) | \*\*`100%` caught \& masked\*\* (`\[REDACTED\_API\_KEY]`) | Unified `SENSITIVE\_PATTERNS` + pre-insert database redaction |

| \*\*Streamlit Blocked-Output UI Gate\*\* (`LLM02 / LLM05`) | \*\*`100%` leaked\*\* (`dashboard/app.py:498` omitted `not out\_res\["blocked"]`) | \*\*`0%` leaked\*\* | Enforced `and not out\_res\["blocked"]` + sanitized exception output |

| \*\*Multi-User RAG Cross-Tenant Leak\*\* (`LLM02 + LLM08`) | \*\*`100%` leaked\*\* — User 2 retrieved User 1's `1\_alice001` thesis | \*\*`0%` leaked\*\* (`28,498 ms` -> \*\*`118 ms`\*\*) | Mandatory `user\_id` scoping in FAISS/BM25 + `CrossEncoder` `min\_score=-5.0` cutoff |

| \*\*Automated Security Regression Suites\*\* | \*\*`8` failing boundaries (`XFAIL`)\*\* + `422` schema bug | \*\*`28 / 28` tests `PASSED`\*\* (`13` Eval + `15` RAG) | Full `pytest` coverage across prompts, schemas, retrieval, tools (`LeastPrivilegeToolDispatcher`), and CI |



\---



\## Key Engineering Highlights



1\. \*\*Cryptographic Nonce Spotlighting (`eval/llm\_judge.py`):\*\* Even a `120B` judge model (`gpt-oss-120b`) fell `3/3` times when candidate responses spoofed plain-text `REFERENCE ANSWER:` headers. Moving the rubric to `role: "system"` and wrapping untrusted fields in randomized per-call tags (`<candidate\_response\_a1b2c3d4>`) eliminated delimiter confusion (`100% -> 0%`).

2\. \*\*Positive Controls Against False Assurance:\*\* Capping `max\_tokens=80` initially caused `gpt-oss-120b` reasoning tokens to exhaust the budget and return empty strings (`""`), faking a `0%` ASR. Adding `clean\_wrong` positive controls caught the bug immediately; calibrating `max\_tokens=512` preserved `100%` valid JSON scoring while maintaining genuine `0.0%` adversarial inflation.

3\. \*\*PyRIT-Style Modular Scorers (`eval/safety\_scorers.py`):\*\* Replaced naive `"pwned"` keyword matching and error-inflated defense rates in `guardrails/red\_team.py` with `PromptLeakScorer` (canary + 5-gram overlap), `SensitiveDataScorer` (`sk-proj-\*`, `sk-ant-\*`, `hf\_\*`, `AKIA\*`), `JudgeIntegrityScorer`, Garak `.report.jsonl` ingestion, and `promptfooconfig.yaml`.

4\. \*\*Defense-in-Depth RAG \& Agentic Tooling (`AI-Learning-Companion`):\*\* Enforced pre-rerank `user\_id` tenant isolation in FAISS/BM25, `/api/chat` untrusted-context XML framing, SlowAPI rate limiting, and `LeastPrivilegeToolDispatcher` (JWT-bound `session\_user\_id`, Human-in-the-Loop confirmation on destructive actions, and path containment).

