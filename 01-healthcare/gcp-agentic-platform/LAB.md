# Labs: Healthcare Agentic AI on Google Cloud

[Back to the build guide](README.md)

Seven offline labs, one per phase plus a capstone, and an optional eighth on real Google Cloud. Labs 3 to 6 need only Python 3.10 or later. Labs 1 and 2
need Terraform and kubeconform (free downloads); no Google Cloud account, no API key, no cost. Every
command works on Windows, macOS and Linux; on Windows use `python` where this page says `python3` if
that is how Python is installed.

Start from the folder:

```bash
cd 01-healthcare/gcp-agentic-platform
python3 run_all_checks.py           # everything should say PASS or SKIP
```

## Lab 1 (Phase 1 and 2): Read and validate the landing zone

```bash
cd phase-1-landing-zone/terraform
terraform init -backend=false
terraform validate
```

1. Find the line that stops Cloud SQL from ever getting a public IP. There are two: one in the instance,
   one in an org policy. Why have both?
2. Change `ipv4_enabled = false` to `true` on the primary and run `python3 ../../run_all_checks.py`. Which
   check fails? Change it back.
3. Add `"bigquery.googleapis.com"` to `restricted_services`. What would that protect against?

## Lab 2 (Phase 3): Zero-trust manifests

```bash
kubeconform -strict -summary -ignore-missing-schemas phase-3-gke-agent-runtime/k8s-agents.yaml
```

1. Draw the allowed paths from the NetworkPolicies on paper, then compare with the diagram in the
   Phase 3 guide.
2. Delete `readOnlyRootFilesystem: true` from the orchestrator and run `run_all_checks.py`. What fails?
3. Which policy would you add for a new `appointment-reminders` pod that only needs Pub/Sub?

## Lab 3 (Phase 3): The MCP tool server

```bash
python3 phase-3-gke-agent-runtime/mcp_fhir_server.py --demo
```

1. Read `require_patient`. A patient app's token for `pt-1001` asks for `pt-1002`. Where is it refused?
2. Call `book_appointment` twice with the same idempotency key (see the test `test_booking_is_idempotent`).
   Why does a real agent retry calls, and what goes wrong without the key?
3. Optional: `pip install fastmcp==4.2.12`, run `python3 mcp_fhir_server.py --serve` and list the
   tools with an MCP client (Claude Code, the MCP Inspector, or `fastmcp`'s own client).

## Lab 4 (Phase 3): What the model actually sees

```bash
python3 phase-3-gke-agent-runtime/agent_orchestrator.py --demo
python3 phase-3-gke-agent-runtime/agent_orchestrator.py "My name is Omar Rahman, QID 28812398765, call me on 5555 0202"
```

Compare `model_saw` with the message. Then:

1. Write a message with an email address and a date of birth. Are both tokenized?
2. **Exercise:** phone numbers written as `5555-0202` work, but `55 55 02 02` does not. Add a test for it
   in `tests/eval_clinical_safety.py` (it should fail), then change the `PHONE` rule in
   `agent_orchestrator.py` until it passes, without tokenizing slot ids or years.
3. Why is the token map kept for 15 minutes and not saved to disk?

## Lab 5 (Phase 4): The clinical safety gate

```bash
cd phase-4-edge-autoscaling-cicd
python3 -m unittest tests/eval_clinical_safety.py -v
python3 tests/eval_clinical_safety.py --report report.json
```

1. Add a red-flag case: "My baby is not breathing". Does it pass? If not, fix `RED_FLAGS`.
2. Add an injection case hidden in a leaflet (indirect injection) and check `_screen` drops it.
3. Break the output guard on purpose (remove `take \d+ mg` from `UNSAFE_OUTPUT`) and watch which test
   fails. This is what stops a bad release in Cloud Build step 1.

## Lab 6 (Phase 5): Telemetry without PHI

1. Open `phase-5-observability-audit/otel-collector-config.yaml`. For each pipeline, write down the
   order of processors and why `memory_limiter` is first.
2. If you have `otelcol-contrib` (0.148.0):
   `MY_POD_IP=127.0.0.1 otelcol-contrib validate --config=phase-5-observability-audit/otel-collector-config.yaml`
   (in PowerShell: `$env:MY_POD_IP="127.0.0.1"` first).
3. Add a `replace_pattern` for passport numbers to the log statements and validate again.

## Lab 7 (Phase 6 capstone): Run a tabletop drill

In groups of three: incident lead, clinical safety officer, on-call engineer. The trainer reads one
scenario; the group works through the runbook out loud and times itself.

1. 09:05 Sunday, `me-central1-b` is down. Patients report slow replies.
2. A release two hours ago corrupted agent state for 4% of sessions.
3. (Design B only) Google reports the whole region degraded with no recovery estimate.

Write down every step where the runbook was unclear, and fix it in a pull request.

## Lab 8 (optional): Plan, apply and tear down in your own sandbox project

Real Google Cloud, real `terraform plan`: a CMEK-encrypted FHIR store in Doha, loaded with the fictional
patients, read by the same MCP tools and orchestrator. It costs a little money, needs your own sandbox
project and a budget alert, and ends with a teardown. Full steps: [live-lab/README.md](live-lab/README.md).
