# Brightly Bank, stage 4: sandbox

## Environments

| Environment | Who | Data | Model tier | Reaches production? |
|---|---|---|---|---|
| Sandbox (laptop) | Each engineer | Synthetic | Mock, vLLM CPU tiny model, Claude with a sandbox key and a low spend cap | No |
| Dev (shared cluster) | Team | Synthetic | vLLM on one GPU, Claude dev key | No |
| Preprod | Release candidates | Synthetic at production scale | As production, smaller | No |
| Production | Customers | Real | vLLM in 3 zones, Claude production key | Yes |

Secrets: a separate key per environment from the secrets manager; spend caps per key; nobody copies a
production key to a laptop.

## Model card

| Field | Value |
|---|---|
| Model | Open-weight instruction model, exact repository and revision pinned (chosen in stage 6 from three candidates) |
| Licence | Read by legal; permits commercial use in our setting |
| Where it runs | vLLM, image by digest, bank cluster, 3 zones |
| Data terms | All processing in the bank's network; nothing leaves |
| Serving settings | `--max-model-len 8192`, FP8 weights after the quantised variant passed the PII and golden suites |
| Owner | ML platform lead |
| Used for | Turns that contain card numbers: card questions, declined payments |
| Must not be used for | Policy answers, transfers, anything outside card-data turns |
| Evaluation | PII suite 100%; golden card subset 91% (Claude path: 96%); safety 100% |
| Sandbox stand-in | The tiny random-weight model in [`deploy/tiny-model`](../deploy/tiny-model/): same API and serving stack, no meaningful answers |
