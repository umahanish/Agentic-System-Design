# Step 01: Decide what you build

[Blueprint](../README.md) · next: [02 Accounts, region and budget](02-accounts-region-budget.md)

**Goal:** decide how the model behind Brightly Bank is supplied, and write the decision down before
you create anything in a cloud.

## Why

"Build an LLM for production" can mean four very different jobs, with costs that differ by a factor of
a thousand. Most of the infrastructure in the later steps depends on which one you choose: a managed
model needs quota and a private endpoint; a self-hosted model needs GPU nodes, an image with weights,
and autoscaling on a queue; fine-tuning adds a training pipeline and a registry.

| Option | What you do | Pick it when | Cost and effort |
|---|---|---|---|
| **Call a managed model** | Call Claude through Amazon Bedrock, Microsoft Foundry or Google's Gemini platform | Almost always the first choice: best quality per dollar, no GPUs to run | Pay per token; you run the app, not the model |
| **Serve an open-weight model** | Run a model you downloaded on your own GPUs with vLLM | Data that must not leave your control or country; a steady, high volume where owning beats renting | GPU nodes by the hour; you run upgrades, scaling and on-call |
| **Adapt a model** | Better prompts, retrieval (RAG), or a small fine-tuned adapter (LoRA) on an open-weight model | Measurements show a gap that prompts and retrieval cannot close (style, format, a narrow task) | A training pipeline, a dataset you must keep clean, a registry |
| **Pretrain a model** | Train a foundation model from scratch | Almost never outside AI labs | Thousands of GPUs for months |

Adapt in this order, and stop as soon as the evals pass: **prompt, then retrieval, then fine-tune**.
Each step costs more to build and to keep current than the one before it.

## Do it

1. Write the facts that decide it, in one line each: which data must stay in which country; how many
   turns a day (step 14 turns customers into turns); the quality bar (the eval suites in step 12).
2. Check where the managed model runs. Claude is on all three clouds ([Bedrock](https://platform.claude.com/docs/en/build-with-claude/claude-in-amazon-bedrock),
   [Foundry](https://platform.claude.com/docs/en/build-with-claude/claude-in-microsoft-foundry), the Gemini platform),
   but not in every region: check the region list for the region your data must stay in.
3. Fill in an ADR with the [template](../../problem-to-production/templates/adr.md): the option you
   chose, two you rejected, and the fact behind each.

Brightly Bank's decision ([ADR-001 in the worked example](../../problem-to-production/worked-example/02-business-case.md)):
Claude through the enterprise platform for about 95% of turns, after a PII router removes card data;
a self-hosted open-weight model in-country for the 5% of turns that carry card data. No fine-tuning at
launch: the eval suites passed with prompts and retrieval. A LoRA adapter for the self-hosted model is
planned if the card-dispute suite stays below its target (step 11 shows the pipeline).

The same choice comes back for every other AI building block, from agent memory to document reading.
The [AI services guide](../ai-services/README.md) applies these questions to each one, on each cloud.

## Check it worked

- The ADR names the data residency rule and the region list you checked, with the date.
- Someone outside the team can read the ADR and say why fine-tuning is or is not in the first release.

## Common mistakes

- **Fine-tuning first.** A fine-tuned model is a new artefact to version, evaluate, secure and retrain
  every time the base model changes. Measure prompts and retrieval first.
- **"No lock-in" as the only reason to self-host.** Two serving stacks double the work. Name the fact
  (residency, volume, latency) that requires the second one.
- **Choosing by habit.** Write the residency fact first; it removes options before anything else does.

## Best-practice checklist

- [ ] The decision is an ADR, with the date and the facts behind it
- [ ] Residency is answered before cost and convenience
- [ ] Adaptation is planned in the order prompt, retrieval, fine-tune, with an eval that decides each step
- [ ] The self-hosted part, if any, has a named reason and a named owner for on-call
