# Security and dependencies

- Never commit API keys. Copy `.env.example` to `.env` locally; in GitHub Actions use repository secrets.
- Keep SSL verification enabled. Do not use `verify=False`.
- Do not place API keys in URL query strings; use provider-supported headers.
- Remove mock positive analysis: missing data must produce Insufficient data.
- Pin Python dependencies after a tested install, then commit the lock/requirements update. `requirements.txt` is the starting manifest, not proof of a tested environment.
- Dashboard dependencies are locked by `dashboard/package-lock.json`; CI should use `npm ci` once the lockfile is regenerated and verified in sync with `dashboard/package.json`.
- Generated reports, raw vendor snapshots and personal holdings stay out of public commits unless licence and privacy checks pass.

## Adding API keys for GitHub Actions

The daily workflow reads these repository secrets (names must match exactly):

- `OPENAI_API_KEY`
- `GEMINI_API_KEY`
- Later, for the NGX data layer: `KOBO_TERMINAL_API_KEY`, `MANSA_API_KEY`, `NGN_MARKET_API_KEY`

Steps (repository owner only, in the GitHub website):

1. Open the repository on GitHub.
2. Go to **Settings -> Secrets and variables -> Actions**.
3. Click **New repository secret**.
4. Name: `OPENAI_API_KEY`. Secret: paste the key from your OpenAI account. Click **Add secret**.
5. Repeat for `GEMINI_API_KEY` if you want Gemini-backed analysis.
6. Re-run **Actions -> Daily Market Analysis & Deployment -> Run workflow** to verify.

Rules:

- Paste keys only into GitHub's secret form or a local `.env` file. Never commit a key, paste it in chat, an issue, a PR, or a screenshot.
- GitHub secrets are write-only after saving: you cannot view them again, only replace or delete them.
- If a key is ever exposed, revoke/rotate it at the provider first, then update the secret. Deleting a commit does not undo exposure.
- Local runs use `.env` (gitignored). Copy `.env.example` and fill values locally.

## Dashboard lockfile note

On 1 Jan 2027 CI failed `npm ci` because `dashboard/package.json` and
`dashboard/package-lock.json` were out of sync (missing `@emnapi/*` entries).
CI temporarily uses `npm install --no-audit --no-fund`.

Proper fix, when local execution is approved: run `npm install` inside
`dashboard/`, commit the regenerated `package-lock.json`, then restore
`npm ci` in `.github/workflows/daily_analysis.yml` and verify a green run.
Regenerating the lockfile inside CI and committing it back automatically is
possible but not recommended without review: it can mask dependency changes
and create noisy bot commits. Prefer a reviewed local regeneration.

## Free LLM providers

Optional extra secrets: `GROQ_API_KEY`, `OPENROUTER_API_KEY`,
`CLOUDFLARE_API_TOKEN` + `CLOUDFLARE_ACCOUNT_ID`. Rotation, budget caps and
the exact add-a-key steps are in `docs/LLM_PROVIDERS.md`. A secret only
reaches the pipeline once `.github/workflows/daily_analysis.yml` maps it in
the pipeline step `env:` block.
