<div align="center">

# 🛡️ LLM Eval Platform

**Enterprise LLM Evaluation, Safety Guardrails & CI/CD Regression Platform**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Tests](https://img.shields.io/badge/tests-13%2F13%20passing-brightgreen)](#-testing)
[![Streamlit](https://img.shields.io/badge/dashboard-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](#-dashboard)
[![CI/CD](https://img.shields.io/badge/CI%2FCD-GitHub%20Actions-181717?logo=githubactions&logoColor=white)](#-ci--cd-quality-gates)

*Evaluate LLM outputs, red-team your prompts, and block quality regressions before they ship.*

</div>

---

## 📖 Overview

Teams ship LLM features fast — and regressions faster. A prompt tweak silently tanks answer quality, a jailbreak slips past "fixed" guardrails, a judge model starts inflating scores. Nobody notices until production does.

**llm-eval-platform** is an end-to-end system for catching exactly that:

1. **Evaluate** — run LLM outputs through LLM-as-a-Judge scoring + reference metrics (ROUGE, BERTScore, RAGAS)
2. **Red-team** — attack your own pipelines with PyRIT-style safety scorers, prompt-leak canaries, and Garak reports
3. **Gate** — enforce score bounds, schema validity, and safety thresholds in CI so regressions never merge

> 📄 **Want the deep dive?** Read the [**End-to-End Security Hardening Case Study**](SECURITY_CASE_STUDY.md) — real before/after attack success rates, judge-manipulation exploits, and the fixes (100% ASR → 0.0% across seven attack classes).

---

## ✨ Features

| Module | What it does |
|---|---|
| 🔍 **LLM-as-a-Judge** | Hardened judge pipeline (`eval/llm_judge.py`) — system-role rubric isolation, per-call randomized spotlighting tags, strict 1–5 output bounds, fail-closed validation |
| 📊 **Reference Metrics** | ROUGE, BERTScore, and RAGAS scoring alongside judge scores (`eval/metrics.py`, `eval/aggregator.py`) |
| 🎯 **Eval Runner** | Orchestrate evaluation runs end-to-end (`eval/runner.py`) with isolated quality runs |
| 🔴 **Red-Teaming** | PyRIT-style modular scorers: prompt-leak detection (canary + 5-gram), sensitive-data detection (`sk-*`, `AKIA*`, `hf_*`), judge-integrity checks, Garak `.report.jsonl` ingestion |
| 🚧 **Guardrails** | Input/output guardrails with blocked-output enforcement — fail closed, never launder invalid scores |
| 📈 **Dashboard** | Streamlit + Plotly observability dashboard for runs, scores, and guardrail events |
| 🗄️ **Storage** | Supabase (Postgres) with CHECK constraints + Redis for run isolation |
| 🚀 **CI/CD Quality Gates** | GitHub Actions regression gate — tests + score bounds enforced on every push |

---

## 🏗️ Architecture

```
llm-eval-platform/
├── eval/                 # Evaluation engine
│   ├── llm_judge.py      #   Hardened LLM-as-a-Judge (spotlighting, strict bounds)
│   ├── runner.py         #   Run orchestration
│   ├── metrics.py        #   ROUGE / BERTScore / RAGAS
│   ├── safety_scorers.py #   PyRIT-style safety & leak scorers
│   └── aggregator.py     #   Score aggregation
├── guardrails/           # Red-team harness & guardrails
│   └── red_team.py       #   Attack suites & defense metrics
├── dashboard/
│   └── app.py            # Streamlit observability dashboard
├── storage/              # Supabase / Redis persistence layer
├── config/               # Model, scorer & threshold configuration
├── ci/                   # CI regression-gate logic
├── tests/                # pytest suite (13/13 passing)
├── .github/workflows/    # GitHub Actions CI/CD
├── promptfooconfig.yaml  # Promptfoo eval configuration
└── SECURITY_CASE_STUDY.md
```

**Stack:** Python • LiteLLM • Supabase • Redis • Streamlit • Plotly • Pytest • GitHub Actions

---

## 🚀 Quickstart

**1. Clone & install**

```bash
git clone https://github.com/gautam-naik/llm-eval-platform.git
cd llm-eval-platform
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

**2. Configure environment**

Create a `.env` in the project root:

```env
# Model provider (via LiteLLM)
OPENAI_API_KEY=your-key-here

# Storage
SUPABASE_URL=your-project-url
SUPABASE_KEY=your-service-key
REDIS_URL=redis://localhost:6379
```

> ⚠️ Never commit `.env`. Keys are redacted pre-insert by the built-in `SENSITIVE_PATTERNS` layer — but the first line of defense is keeping them out of git.

**3. Run the dashboard**

```bash
streamlit run dashboard/app.py
```

**4. Run the test suite**

```bash
pytest -q
# 13 passed
```

---

## 🛡️ Security Case Study

This project started as an eval platform and became a security study — seven attack classes were reproduced against the pipeline, then engineered shut:

| Attack | Before | After |
|---|---|---|
| Judge field/delimiter spoofing | **100% ASR** | **0.0%** |
| Judge scale overflow (`10/5`) | **100% ASR** | **0.0%** |
| Judge JSON mimicry | **60% ASR** | **0.0%** |
| Score laundering on parser crash | silent fallback | fails closed |
| System-prompt extraction (canary leak) | **100% bypass** | **0.0%** |
| Modern API-key leak (`sk-proj-*`) | **0% caught** | **100% redacted** |
| Blocked-output UI leak | **100% leaked** | **0% leaked** |

**Key fixes:** cryptographic nonce spotlighting • system-role rubric isolation • Pydantic `StrictInt(1..5)` + Postgres `CHECK` • positive controls against false assurance • fail-closed judge validation.

Full write-up with methodology → [`SECURITY_CASE_STUDY.md`](SECURITY_CASE_STUDY.md)

---

## 🧪 Testing

```bash
pytest -v
```

- **13/13 tests passing** across judge integrity, scorer behavior, schema bounds, and guardrail gates
- CI runs the suite on every push — quality runs are isolated, failures block the merge

---

## 🗺️ Roadmap

- [ ] Live hosted demo (rate-limited, demo mode)
- [ ] Multi-model judge panel (cross-model score agreement)
- [ ] Historical regression trending across runs
- [ ] Promptfoo / Garak CLI wrappers as first-class commands

---

## 👤 Author

**Gautam Prasanna Naik** — building in LLM evaluation & AI safety.

- GitHub: [@gautam-naik](https://github.com/gautam-naik)
- Related: [AI-Learning-Companion-powered-by-Advanced-RAG](https://github.com/gautam-naik/AI-Learning-Companion-powered-by-Advanced-RAG) — multi-user RAG platform with tenant isolation & least-privilege tooling

---

<div align="center">

⭐ **If this helped you evaluate (or attack) your own LLM pipeline — star the repo.**

</div>
