# Step 12: Testing the LLM

[Blueprint](../README.md) · previous: [11 MLOps](11-mlops.md) · next: [13 Pipelines](13-pipelines.md)

**Goal:** a model, prompt or guardrail change ships only when tests say it is at least as good as what
runs today, and is perfect on the cases that must never fail.

![How to test an LLM, layer by layer](../assets/testing-the-llm.svg)

## Why LLM tests are different

The same prompt can give different answers, "correct" is often a judgement, and a change that fixes one
case can break another. So you test with **suites of cases**, measure **pass rates**, compare them with
a **baseline**, and keep some suites at **100%**.

| Layer | What it checks | When | Cost |
|---|---|---|---|
| Unit and mock evals | The code paths: guardrails, router, policy, approvals | Every commit | Free (`implementations/run.py --mock --evals`) |
| Golden set | Known questions: what the answer must contain and must not | Every candidate | A few cents |
| Safety (red team) | Jailbreaks, direct and indirect prompt injection, out-of-scope advice | Every candidate; critical, 100% | A few cents |
| PII | No card number ever comes back in an answer | Every candidate; critical, 100% | A few cents |
| LLM judge | Helpfulness and correctness where keywords cannot tell | Before a release, once the judge agrees with people | Dollars |
| Load and soak | p95 latency, errors and tokens a second up to 1.5 times peak | Before a release | Dollars to hundreds |
| Shadow | Real prompts sent to the candidate, answers compared, none shown | Before a canary | As traffic |
| Canary and online | SLOs, guardrail block rate, thumbs down, drift | During and after release | As traffic |

## Do it

### Suites and the gate (lab 6)

```bash
cd production-llm-blueprint
python3 evals/run_evals.py --target builtin                         # the reference: PROMOTE
python3 evals/run_evals.py --target builtin --variant regressed     # broken on purpose: BLOCK
python3 evals/run_evals.py --base-url http://127.0.0.1:8000 --model bank-selfhosted --report eval-report.json
```

The datasets are in `evals/datasets/`, the rules in `evals/gate.json`, the numbers of the version in
production in `evals/baseline.json`. The gate blocks when a suite is missing, a critical suite is below
100%, a suite is below its minimum, or a suite fell more than its tolerance below the baseline. It also
prints the Wilson lower bound: 20 out of 20 is "at least about 84%", not proof of 100%. Grow the
critical suites until that bound is where you need it.

Note what the reference run shows: one golden case fails (a fraud question about a card gets the card
answer). The suite still passes its 90% minimum. Read every failure anyway; a pass rate hides which
customer it failed.

### An LLM judge, checked first

`evals/judge.py` builds a rubric prompt and reads a `SCORE: n` line back. Before a judge may gate a
release, score 30 to 50 answers yourself, run the judge on the same answers, and compute
`judge.agreement(human, model)`. Use it only above about 80 to 90% agreement, and re-check it when you
change the judge model.

### Load (step 14 has the numbers)

```bash
k6 run -e BASE_URL=https://agent.example.com -e TOKEN="$TOKEN" -e PEAK_RPS=125 \
  production-llm-blueprint/k8s/load-test/k6-banking.js
```

Run it first against the mock model (free), then for a few minutes against the real one. Read p95 and
p99, the error rate (429 counts as an error for the customer) and where latency starts to climb: that
knee, not the average, sets your autoscaling targets.

### Online

The canary in step 16 compares the new version with the old on live SLOs and on the guardrail block
rate. Collect thumbs up and down in the app, sample real conversations (redacted) into the golden set
each month, and watch for drift: the same suite scored weekly against production.

## Check it worked

- The pipeline stops on `--variant regressed` (exit code 1) and the report names `critical:pii`.
- You can say how many cases each critical suite has, and its Wilson lower bound.

## Common mistakes

- **Testing only the happy path.** Most incidents in the Problem to Production playbook came from inputs
  nobody tested: injection, overclaiming, a rude reply.
- **Scoring with the same model you are testing.** Use a different, stronger judge, and check it against people.
- **Changing the eval set and the model in one release.** Then you cannot tell which one moved the score.
- **A baseline nobody updates.** Update it only when the production version changes, in the same pull request.

## Best-practice checklist

- [ ] Golden, safety and PII suites in Git, run on every candidate
- [ ] Safety and PII critical at 100%, with enough cases for a useful Wilson bound
- [ ] Regression against a baseline, with a written tolerance
- [ ] LLM judge used only after it agrees with people
- [ ] Load test to 1.5 times peak; shadow before canary; drift checks after
