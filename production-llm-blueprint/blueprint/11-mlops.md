# Step 11: MLOps: data, adapt, register, promote

[Blueprint](../README.md) · previous: [10 Guardrails](10-guardrails.md) · next: [12 Testing the LLM](12-testing-the-llm.md)

**Goal:** every model version in production can be traced to its data, code, weights and eval results,
and it got there one checked stage at a time.

## Why

In an LLM system "the model" is a bundle: base weights and their revision, an adapter if you
fine-tuned, the dataset version, the system prompt, the serving settings, and the guardrail version.
Change any one and the behaviour changes. MLOps for LLMs is mostly about versioning that bundle,
gating it with evals, and being able to roll it back in one step.

## The lifecycle

```mermaid
flowchart LR
    D[Data<br/>check_dataset.py] --> A[Adapt<br/>prompt, RAG or LoRA]
    A --> P[Package<br/>image with weights, by digest]
    P --> S[Sign<br/>cosign, SBOM]
    S --> E[Evaluate<br/>suites + gate, step 12]
    E --> R[Register<br/>registry.py, lab 7]
    R --> PR[Promote<br/>pull request per stage]
    PR --> C[Canary<br/>step 16]
    C -. monitoring, drift, feedback .-> D
```

## Do it

1. **Check the data before any training job.** `mlops/check_dataset.py` refuses chat-format errors,
   duplicates, card numbers (lab 5's Luhn check) and leakage, where an eval prompt also appears in the
   training data, so the model would be graded on questions it memorised.

   ```bash
   python3 production-llm-blueprint/mlops/check_dataset.py production-llm-blueprint/mlops/sample-data/train.jsonl \
     --eval production-llm-blueprint/evals/datasets/golden.jsonl
   ```

2. **Adapt, only if step 12 shows a gap.** For a LoRA adapter on the self-hosted model, run the training
   as a managed job so the GPUs exist only while it runs:

   | AWS | Azure | Google Cloud |
   |---|---|---|
   | SageMaker training job | Azure Machine Learning command job | Gemini platform managed training job |
   | SageMaker Model Registry | Azure Machine Learning registry | Gemini platform Model registry |

   The MLOps pipeline's `train` job builds the course's tiny test model so the pipeline runs end to end
   for free; replace that one job with your managed training job.

3. **Package by digest.** Bake the weights into an image (`problem-to-production/deploy/tiny-model/Dockerfile`
   shows how), build it with an SBOM and provenance, sign it, and from then on refer to it only by
   `@sha256:` digest.
4. **Evaluate** with step 12's harness against a candidate server started from that digest.
5. **Register** the bundle with its lineage, then **promote** it one stage at a time. `mlops/registry.py`
   uses lab 7's rules: a new base model is a major version, new data minor, anything else a patch;
   promotion goes dev, staging, prod, never skipping; prod needs a passing gate and two approvals.

   ```bash
   cd production-llm-blueprint/mlops
   python3 registry.py register --registry registry.json --image-digest sha256:<digest> \
     --dataset v2 --base-model open-weight-8b@rev-a1 --eval-report eval-report.json --git-sha <sha>
   python3 registry.py promote --registry registry.json --digest sha256:<digest> --to staging \
     --overlays ../k8s/overlays
   python3 registry.py show --registry registry.json
   ```

   `promote` pins the new digest in the overlays. Commit that change in a pull request: merging it is
   the deploy (step 13), and reverting it is the rollback.

## Check it worked

- For the version running in prod you can name, from the registry alone: the image digest, the dataset
  version, the git commit, the eval decision and who approved it.
- `registry.py promote --to prod` refuses a version that skipped staging or failed the gate.

## Common mistakes

- **Versioning the weights but not the prompt.** A prompt change is a release with its own eval run.
- **Training data that contains the eval set.** Scores go up, quality does not.
- **Real customer conversations in a training set without a legal basis and redaction.** Mask first, and
  keep the dataset out of Git.
- **A registry nobody reads.** Put the registry version on every audit record and every trace (step 15).

## Best-practice checklist

- [ ] Data checked automatically before every training run: format, duplicates, PII, leakage
- [ ] The bundle (weights, adapter, data, prompt, config, guardrail) versioned together
- [ ] Images built with SBOM and provenance, signed, referenced by digest
- [ ] Promotion one stage at a time, with the eval report attached and two approvals for prod
- [ ] Rollback is a revert of one commit, tested before go-live
