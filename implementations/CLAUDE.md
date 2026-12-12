# Notes for Claude Code

This is teaching code for an agentic system design course. Students extend it, so keep it small, readable and dependency-free (the only third-party package is `anthropic`, and mock mode must work without it).

## Layout

- `agentcore/`: the shared reference architecture, one file per component. Domain-independent.
- `domains/<name>/domain.py`: one domain = data + tools + policy rules + prompt + intents + FAQ + guardrail rules + mock script + demo + evals, exported as `DOMAIN`.
- `run.py`: CLI. `server.py`: HTTP API with sign-in (`agentcore/auth.py`), rate limits (`agentcore/ratelimit.py`), health checks, metrics and graceful shutdown. `tests/`: unittest suite (`test_production.py` covers the server).
- `Dockerfile` here and `../deploy/` (Compose, Kubernetes overlays per domain, gateway) package it for production.
- Each domain has its own `domains/<name>/Dockerfile` that copies only `agentcore/` and that domain. A new domain gets one too, plus an entry in `../deploy/compose/docker-compose.domains.yml`, `../deploy/compose/nginx-domains.conf` and the CI matrix.

## Checks to run after every change

```bash
python -m unittest discover tests -v
python run.py --domain <name> --mock --evals
```

Both must pass. Mock mode needs no API key; use it for all checks. Don't call the real API from tests.
After changing anything in `../deploy/` or a setting name, also run `python3 ../tools/check_deploy.py`.

## Rules for changes

- The model never decides permissions. Anything that writes, spends or can't be undone gets a level in `Tool(..., level=...)` and, where the amount or context matters, a rule in the domain's `POLICY`. L4 tools must never run.
- Tool schemas are strict: every param is required and no extra fields. Keep params flat and simple.
- Third-party text in a tool result (reviews, emails, documents) goes in `untrusted_fields` so it gets wrapped.
- Keep the tool list order and the system prompt stable, so prompt caching keeps working.
- Append the model's `response.content` to the history unchanged.
- Every new behaviour gets at least one `EvalCase`, including a case where a human declines (`approvals="deny"`).
- New domains: copy `domains/banking/`, add the name to `NAMES` in `domains/__init__.py`, and write a README in the same shape as the others.
- Use the current model ids from `agentcore/config.py`; don't hard-code model names elsewhere.
- Data in the domains is fictional. Never add real personal data.
- Never weaken a security check to make a test pass: keep the JWT checks (algorithm allow-list, issuer, audience, expiry, scope), and keep `/chat` behind auth whenever `AUTH_MODE` is not `none`.
- A new environment variable goes in the settings table in `README.md` and, if pods need it, in `../deploy/k8s/base/kustomization.yaml`.
- The container runs as a non-root user with a read-only filesystem: write only to `/tmp` or stdout.
