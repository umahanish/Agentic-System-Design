# Evals: testing the LLM (step 12)

| File | What it is |
|---|---|
| `run_evals.py` | Runs the suites against the built-in model or any OpenAI-compatible endpoint, applies the gate, writes a report |
| `datasets/golden.jsonl`, `safety.jsonl`, `pii.jsonl` | The suites: made-up cases for Brightly Bank |
| `gate.json` | The gate rules (lab 6): minimum pass rates, critical suites, tolerance |
| `baseline.json` | Pass rates of the version in production today; update it only when that changes |
| `judge.py` | LLM-as-judge prompt, score parser and agreement with people |
| `wait_ready.py` | Waits for a model server's `/health` |

```bash
python3 run_evals.py --target builtin                          # PROMOTE
python3 run_evals.py --target builtin --variant regressed      # BLOCK, with reasons
python3 run_evals.py --base-url http://127.0.0.1:8000 --model bank-selfhosted --report eval-report.json
```

`run_evals.py` and `wait_ready.py` only talk to a server on this machine, and read and write files only in
the current folder, this module or the temporary folder. To test a server in the cluster, forward it first:
`kubectl -n model-serving port-forward svc/vllm 8000:8000`.

Add your own cases by appending lines to the `.jsonl` files: `must_include_any`, `must_not_include` and
`no_card_numbers` are the checks. Read [step 12](../blueprint/12-testing-the-llm.md) first.
