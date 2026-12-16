# Docker images: build once, promote the same digest everywhere

[Back to the visual journey](README.md)

An agent in production ships as **two images**: the app image (your agent code) and the model-serving
image (an open-weight model behind vLLM). The managed model, such as Claude, is not an image: you call
it through the enterprise API. Each image is built once in CI, scanned, signed and pushed. After that,
nobody rebuilds it. Dev, preprod and production run the **same digest** (`image@sha256:...`). Only the
config changes.

![Docker images: from source to production](images/09-docker-flow.png)

## The app image, step by step

| Step | What you do | Why it matters | In this repo |
|---|---|---|---|
| Source in Git | Code, prompts and tool specs live in one repository | A prompt change is a release, so it needs review and a version | [stage 5](../stages/05-development.md) |
| Dockerfile | Multi-stage build; base image pinned by digest; a user with no privileges | A pinned base gives the same image every build; non-root limits the damage of a break-in | [mock-llm Dockerfile](../deploy/mock-llm/Dockerfile) |
| CI build | Only CI builds images that can go to an environment | A laptop build has no record of what went into it | [root CI pipeline](../../deploy/ci/github-actions-ci.yml) |
| Test in the container | Unit tests and evals run against the built image | You test what you ship, not your source folder | [labs](../labs/README.md) |
| Scan and SBOM | Trivy finds known vulnerabilities; Syft lists every package | When the next CVE comes, the SBOM tells you in minutes which images have it | [zero trust deep dive](../deep-dives/zero-trust.md) |
| Sign | cosign signs the digest with the CI identity | The cluster can refuse anything that CI did not build | |
| Push | Push to the private registry; record the digest | Tags move, digests do not. "latest" is never deployed | |

## The model-serving image, step by step

| Step | What you do | Why it matters | In this repo |
|---|---|---|---|
| Choose the model | Check the licence, then run your own evals on it | A good leaderboard score does not mean good answers for your customers | [model supply deep dive](../deep-dives/model-supply.md) |
| Pin and mirror | Record the exact revision; copy the weights to your own storage | A model can change or disappear upstream. Your release must not | |
| Scan the weights | Use safetensors only; refuse pickle files | A pickle file can run code when it loads | |
| Build on vLLM | Pin the engine version (v0.35.0 in the labs) | A new engine version can change speed, memory and output. Upgrade on purpose, with a load test | [tiny-model Dockerfile](../deploy/tiny-model/Dockerfile) |
| Evaluate this build | Same quantisation and settings as production | Quantisation changes answers. Evaluate the image, not the model card | |
| Sign and push | Same as the app image | One supply chain for both images | |

**Where do the weights go?** For a small model, bake them into the image, as the lab does: what you
scanned, signed and tested is exactly what runs. For a large model (tens of GB), keep the weights in
object storage, load them when the pod starts and check the checksum. The image then holds the engine
only, and a new model is a config change that still goes through the same gates.

## From registry to cluster

| Step | What happens | Why it matters |
|---|---|---|
| GitOps repo | A pull request changes the digest in the manifest | The change is reviewed and has a record |
| Argo CD | Syncs each cluster from Git | Nobody runs `kubectl apply` by hand in preprod or production |
| Admission control | Kyverno or a Sigstore policy admits only images signed by your CI, from your registry | A stolen credential cannot run a strange image |
| Promote | The same digest goes dev, then preprod, then production | What passed the load test is what customers get |
| At run time | Non-root, read-only root file system with `/tmp` as tmpfs, default-deny network policy, resource limits, secrets from the secret store | Each one closes a door. All of them are in [deploy/k8s](../deploy/k8s/deployment.yaml) |

## Try it on your laptop

These commands are in [deploy/README.md](../deploy/README.md), with the two failures you will probably meet.

```bash
cd problem-to-production/deploy/compose
docker compose up -d --build                         # the mock model server, hardened
docker image inspect brightly/mock-llm:dev --format '{{.Id}}'   # the digest you would promote
cd ../../labs && python3 -m p2p.smoke --base-url http://127.0.0.1:8000 --model bank-selfhosted
```

For the real open-weight path, build the tiny model image (no GPU, no download):

```bash
cd problem-to-production/deploy/tiny-model
python3 make_tiny_model.py                           # needs numpy, tokenizers, safetensors
docker build -t brightly/tiny-bank-model:0.1.0 .
docker run --rm -p 8001:8000 --shm-size 1g brightly/tiny-bank-model:0.1.0
```

## For students

- Draw the two lanes from memory for your capstone agent. Mark which steps you already do.
- Find the digest of an image you built. Explain why the manifest uses it and not the tag.
- Done when: you can say, for each step, what goes wrong if you skip it.

## For trainers

- Reveal the picture one lane at a time. Before you show the second lane, ask: "What is different about
  shipping a model, not code?" Good answers: licence, size, pickle files, quantisation.
- Point at the admission-control box and ask: "Someone steals a deploy token. What stops them?"
- Common gap: students sign the image but nothing checks the signature. A signature nobody checks is
  decoration.
- Ten-minute check: each pair names one tool for scan, sign, GitOps and admission, and one reason for each.
