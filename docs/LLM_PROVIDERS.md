# LLM providers: free-tier rotation and budget

Equity Lens runs on free plans. Deterministic Python metrics are computed
first; the LLM is called **once per stock** for synthesis (previously five
calls per stock: technical, fundamental, sentiment, risk, narrative).

## How rotation works

- Only providers with keys configured are used.
- **One primary provider per day**: the starting provider rotates daily
  (`LLM_ROTATION=daily`, default), so OpenAI and Gemini free quotas are not
  both burned every run. Other providers are fallback only when the primary
  returns 429/503/auth/model errors, then the circuit breaker fails fast.
- Pin a primary with `LLM_PRIMARY_PROVIDER=groq` (or gemini/openai/...).
- Fixed order with `LLM_ROTATION=none`.
- Order is configurable: `LLM_PROVIDER_ORDER=groq,openrouter,gemini,openai,cloudflare,anthropic`
  (default shown; free-first).

## Budget and cache

- `LLM_DAILY_CALL_BUDGET` (default 20) and `LLM_RUN_CALL_BUDGET`
  (default = daily) cap HTTP attempts. At the cap the pipeline fails fast
  and the dashboard deploys with the stale-data banner instead of grinding.
- Identical prompts are cached (`LLM_CACHE_PATH`, default
  `.cache/llm_cache.json`, `LLM_CACHE_TTL_HOURS` default 20) and cost
  0 calls on a hit. In GitHub Actions the cache/budget file persists only
  if the workflow caches `.cache/`; within a run it still dedupes and caps.
- `LLM_MAX_TOKENS` default 1800.

A 15-stock run now needs at most 15 synthesis calls, within the default
budget of 20 even with a few fallbacks.

## Providers (all optional, add keys as you get them)

| Provider | Secret(s) | Model env | Default model |
|---|---|---|---|
| Groq | `GROQ_API_KEY` | `GROQ_MODEL` | `llama-3.3-70b-versatile` |
| OpenRouter | `OPENROUTER_API_KEY` | `OPENROUTER_MODEL` | `meta-llama/llama-3.3-70b-instruct:free` (keep the `:free` suffix) |
| Gemini | `GEMINI_API_KEY` | `GEMINI_MODEL` | `gemini-flash-latest` |
| OpenAI | `OPENAI_API_KEY` | `OPENAI_MODEL` | `gpt-4o-mini` |
| Cloudflare Workers AI | `CLOUDFLARE_API_TOKEN` + `CLOUDFLARE_ACCOUNT_ID` | `CLOUDFLARE_MODEL` | `@cf/meta/llama-3.3-70b-instruct-fp8-fast` |
| Anthropic | `ANTHROPIC_API_KEY` | `ANTHROPIC_MODEL` | `claude-3-5-haiku-latest` |

Groq, OpenRouter, OpenAI and Cloudflare are called through their
OpenAI-compatible `/chat/completions` endpoints.

## Adding a free key (Benjamin)

1. Create the free key at the provider (Groq console, OpenRouter keys page,
   or Cloudflare dashboard for Workers AI). Do not paste it in chat.
2. GitHub repo -> **Settings -> Secrets and variables -> Actions ->
   New repository secret**. Name it exactly, e.g. `GROQ_API_KEY` or
   `OPENROUTER_API_KEY`, paste the key, **Add secret**.
3. The workflow must also pass the secret to the pipeline step
   (`env: GROQ_API_KEY: ${{ secrets.GROQ_API_KEY }}` etc. in
   `.github/workflows/daily_analysis.yml`). Adding the secret alone is not
   enough until that env mapping exists.
4. Optional non-secret settings go in **Variables** on the same page:
   `LLM_PROVIDER_ORDER`, `LLM_PRIMARY_PROVIDER`, `LLM_DAILY_CALL_BUDGET`,
   model overrides. They likewise need workflow `env:` mapping from
   `${{ vars.NAME }}`.
5. Re-run **Actions -> Daily Market Analysis & Deployment** and check the
   log line `[INFO] ... provider=... fallbacks=[...]`.

Never commit keys or paste them in chat/issues. Rotate at the provider
first if a key is ever exposed.
