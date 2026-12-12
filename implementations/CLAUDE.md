# Notes for Claude Code

This is teaching code for an agentic system design course. Students extend it, so keep it small, readable and dependency-free (the only third-party package is `anthropic`, and mock mode must work without it).

## Layout

- `agentcore/`: the shared reference architecture, one file per component. Domain-independent.
- `domains/<name>/domain.py`: one domain = data + tools + policy rules + prompt + intents + FAQ + guardrail rules + mock script + demo + evals, exported as `DOMAIN`.
- `run.py`: CLI. `server.py`: minimal HTTP API. `tests/`: unittest suite.

## Checks to run after every change

```bash
python -m unittest discover tests -v
python run.py --domain <name> --mock --evals
```

Both must pass. Mock mode needs no API key; use it for all checks. Don't call the real API from tests.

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
