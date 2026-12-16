# Deploy: the model tier, from a mock to vLLM on Kubernetes

The agent tier (agent containers, load balancer, Kubernetes overlays, Envoy Gateway) is already in
[`../../deploy/`](../../deploy/README.md). This folder adds what that one leaves out: **the model itself**,
served by you, behind the same OpenAI-compatible API the labs use.

| Folder | What it is | Tested in the course sandbox? |
|---|---|---|
| [`mock-llm/`](mock-llm/) | A standard-library model server with fault injection (latency, errors, 429s, queueing). Runs anywhere, in CI too. | Yes: unit tests, Docker build, Compose |
| [`tiny-model/`](tiny-model/) | Makes a 0.4 M-parameter random-weight Llama-style model folder with no download, plus a Dockerfile that bakes it into a vLLM image | Yes: vLLM 0.35.0 CPU image, smoke test and load test passed (2026-12-16) |
| [`compose/compose.yaml`](compose/compose.yaml) | One file, four model servers as profiles: mock, vLLM CPU, vLLM GPU, Ollama | Mock and vLLM CPU yes; GPU and Ollama profiles only `docker compose config` (no GPU, Ollama registry blocked) |
| [`k8s/`](k8s/) | The self-hosted model tier for a cluster: vLLM Deployment spread over zones, PDB, default-deny network policy, no service-account token | Parsed as YAML only; run `kubectl apply -k . --dry-run=server` on your cluster |

## The ladder: climb one rung at a time

```mermaid
flowchart LR
    A["1. Mock server<br/>python3 server.py"] --> B["2. Mock in Docker<br/>docker compose up"]
    B --> C["3. Open-weight model<br/>vLLM on CPU, tiny model"]
    C --> D["4. Real model<br/>vLLM on a GPU"]
    D --> E["5. Kubernetes<br/>k8s/ + ../../deploy"]
    C -. same API .-> F["Enterprise API<br/>Claude via a gateway"]
```

Every rung answers the same smoke test, run from [`../labs`](../labs/):

```bash
python3 -m p2p.smoke --base-url http://127.0.0.1:8000 --model bank-selfhosted
```

### Rung 1 and 2: the mock

```bash
python3 mock-llm/server.py --port 8000                # rung 1, no Docker
cd compose && docker compose up -d --build             # rung 2, hardened container on 127.0.0.1:8000
curl -s -X POST localhost:8000/admin/fault -d '{"error_rate": 0.3}'   # a drill: 30% of calls now fail
```

### Rung 3: a real open-weight serving stack on a laptop CPU

```bash
pip install numpy tokenizers safetensors               # about 30 MB, no PyTorch
cd tiny-model && python3 make_tiny_model.py --out out
cd ../compose && docker compose --profile vllm-cpu up -d   # pulls vllm/vllm-openai-cpu:v0.35.0 (several GB)
docker compose logs -f vllm-cpu                        # wait for "Application startup complete"
```

What we saw on a 4-core, 15 GB machine: healthy after about 2 minutes; smoke test passed; a
step load test met a 400 ms p95 SLO at 4 users and broke it at 8. The answers are nonsense because
the weights are random. That is expected: this rung tests the plumbing (image, volume, KV cache
setting, health check, metrics), not the model.

Two failures you will probably hit, and their fixes, are the first lesson of this rung:

| Symptom | Cause | Fix |
|---|---|---|
| Container exits, `docker inspect` shows `OOMKilled` or the worker dies with exit -9 | vLLM on CPU reserves a large KV cache by default | Set `VLLM_CPU_KVCACHE_SPACE` (GiB), as `compose.yaml` does |
| `RuntimeError: Unsupported CPU attention configuration: head_dim=16` | The CPU attention kernels support only some head sizes | Use a model whose head size is supported (the tiny model uses 64) |

### Rung 4: a real model on a GPU (not tested here)

```bash
docker compose --profile vllm-gpu up -d                # needs an NVIDIA GPU and the container toolkit
```

The profile serves an example open-weight model from Hugging Face. Read the model card and licence
first, pin a revision, and keep `HF_TOKEN` out of Git. In production, bake the weights into your own
image ([`tiny-model/Dockerfile`](tiny-model/Dockerfile) shows the pattern), scan it, sign it and deploy it
by digest. [Model supply](../deep-dives/model-supply.md) walks through every step.

### Rung 5: Kubernetes

Apply the agent tier from [`../../deploy/k8s`](../../deploy/k8s/) and this model tier from [`k8s/`](k8s/).
Read the comments in [`k8s/networkpolicy.yaml`](k8s/networkpolicy.yaml) first: the agent's egress
policy must be opened for the model port, and only the banking agent may reach the model, because card
numbers do.

## Security choices in these files, and why

| Choice | Why |
|---|---|
| Ports bound to `127.0.0.1` in Compose | Nothing on your network can call your sandbox model |
| `cap_drop: ALL`, `no-new-privileges`, read-only root for the mock | A compromised container can do less |
| Weights baked into the image, `HF_HUB_OFFLINE=1`, egress DNS-only on Kubernetes | The model server never downloads anything at run time, so it can't be fed new weights or send data out |
| Image by digest, not tag | A tag can be moved to a different image; a digest can't |
| `--api-key` from a secret, plus the network policy | Two independent checks: identity and network (zero trust) |
| `automountServiceAccountToken: false` | The model server never needs the Kubernetes API |
