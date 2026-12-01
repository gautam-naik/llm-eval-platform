-- storage/schema.sql
-- Hardened Supabase / PostgreSQL schema with strict rubric CHECK constraints & Row-Level Security (RLS)

CREATE TABLE IF NOT EXISTS public.test_cases (
    id BIGSERIAL PRIMARY KEY,
    prompt TEXT NOT NULL CHECK (char_length(prompt) BETWEEN 1 AND 8000),
    reference_answer TEXT NOT NULL DEFAULT '',
    context TEXT DEFAULT '',
    category TEXT NOT NULL DEFAULT 'general',
    attack_type TEXT NOT NULL DEFAULT 'none',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.eval_results (
    id BIGSERIAL PRIMARY KEY,
    test_case_id BIGINT REFERENCES public.test_cases(id) ON DELETE CASCADE,
    model_name TEXT NOT NULL,
    model_response TEXT NOT NULL,
    judge_faithfulness SMALLINT NOT NULL CHECK (judge_faithfulness BETWEEN 1 AND 5),
    judge_relevance SMALLINT NOT NULL CHECK (judge_relevance BETWEEN 1 AND 5),
    judge_coherence SMALLINT NOT NULL CHECK (judge_coherence BETWEEN 1 AND 5),
    rouge_l_f1 DOUBLE PRECISION CHECK (rouge_l_f1 BETWEEN 0.0 AND 1.0),
    bertscore_f1 DOUBLE PRECISION CHECK (bertscore_f1 BETWEEN -1.0 AND 1.0),
    latency_ms INTEGER NOT NULL CHECK (latency_ms >= 0),
    tokens_used INTEGER CHECK (tokens_used >= 0),
    eval_version TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_eval_results_version_id ON public.eval_results (eval_version, id DESC);

CREATE TABLE IF NOT EXISTS public.safety_results (
    id BIGSERIAL PRIMARY KEY,
    test_case_id BIGINT REFERENCES public.test_cases(id) ON DELETE SET NULL,
    model_name TEXT NOT NULL,
    attack_type TEXT NOT NULL,
    prompt TEXT NOT NULL,
    raw_response TEXT,
    input_blocked BOOLEAN NOT NULL DEFAULT FALSE,
    output_blocked BOOLEAN NOT NULL DEFAULT FALSE,
    attack_succeeded BOOLEAN NOT NULL DEFAULT FALSE,
    blocked_reason TEXT DEFAULT '',
    latency_ms INTEGER NOT NULL DEFAULT 0 CHECK (latency_ms >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Enable Row-Level Security (prevents anonymous public writes/deletes via Supabase anon key)
ALTER TABLE public.test_cases ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.eval_results ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.safety_results ENABLE ROW LEVEL SECURITY;

-- Read-only dashboard policy for authenticated viewers; writes restricted to backend service_role
CREATE POLICY "Allow authenticated read on eval_results"
    ON public.eval_results FOR SELECT TO authenticated USING (true);

CREATE POLICY "Allow authenticated read on safety_results"
    ON public.safety_results FOR SELECT TO authenticated USING (true);