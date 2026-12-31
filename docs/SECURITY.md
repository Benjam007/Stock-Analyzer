# Security and dependencies

- Never commit API keys. Copy `.env.example` to `.env` locally; in GitHub Actions use repository secrets.
- Keep SSL verification enabled. Do not use `verify=False`.
- Do not place API keys in URL query strings; use provider-supported headers.
- Remove mock positive analysis: missing data must produce Insufficient data.
- Pin Python dependencies after a tested install, then commit the lock/requirements update. `requirements.txt` is the starting manifest, not proof of a tested environment.
- Dashboard dependencies are locked by `dashboard/package-lock.json`; CI should use `npm ci`.
- Generated reports, raw vendor snapshots and personal holdings stay out of public commits unless licence and privacy checks pass.
