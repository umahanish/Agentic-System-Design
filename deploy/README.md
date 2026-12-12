# Deploy: from laptop to Kubernetes

Everything here runs the same starter code in [`implementations/`](../implementations/). The theory is in
[Production readiness](../00-reference-architecture/05-production-readiness.md); each domain has its own page
(for example [banking](../02-banking/production-readiness.md)).

| Folder | What it is | Try it |
|---|---|---|
| [`../implementations/Dockerfile`](../implementations/Dockerfile) | Small, non-root, read-only container image for the agent server | `docker build -t agent-starter:local implementations` |
| `../implementations/domains/<domain>/Dockerfile` | **One image per domain**: only the shared core and that domain's code, with the domain and its limits fixed inside ([healthcare](../implementations/domains/healthcare/Dockerfile) · [banking](../implementations/domains/banking/Dockerfile) · [airline](../implementations/domains/airline/Dockerfile) · [e-commerce](../implementations/domains/ecommerce/Dockerfile) · [insurance](../implementations/domains/insurance/Dockerfile)) | `docker build -f domains/banking/Dockerfile -t agent-banking:local implementations` |
| [`compose/`](compose/) | Three agent replicas behind an nginx load balancer with a per-IP rate limit, on one machine | see Step 2 |
| [`compose/docker-compose.domains.yml`](compose/docker-compose.domains.yml) | All five domain images at once, two replicas each, one nginx routing `/<domain>/chat` | see Step 2b |
| [`k8s/base/`](k8s/base/) | Deployment, Service, autoscaler (HPA), disruption budget, network policy, config | used by every overlay |
| [`k8s/overlays/<domain>/`](k8s/overlays/) | One per domain: namespace, limits, budgets, min and max pods sized for 1M requests a day | `kubectl apply -k deploy/k8s/overlays/banking` |
| [`k8s/overlays/demo-mock/`](k8s/overlays/demo-mock/) | Classroom cluster demo: mock model, dev token, no API key | see Step 3 |
| [`k8s/gateway/`](k8s/gateway/) | Envoy Gateway: HTTPS, sign-in token checks at the edge, shared per-user rate limits, timeouts, retries | after installing Envoy Gateway |
| [`k8s/addons/`](k8s/addons/) | prometheus-adapter rule for the HPA, KEDA alternative, External Secrets, ServiceMonitor, alerts | as needed |
| [`ci/github-actions-ci.yml`](ci/github-actions-ci.yml) | Test, build, scan and push pipeline (copy it into `.github/workflows` to turn it on) | |

```mermaid
flowchart LR
    U[User app] -->|HTTPS + access token| GW[Envoy Gateway<br/>TLS, JWT check, per-user limit]
    IDP[(Identity provider<br/>Entra ID, Okta, Auth0, Keycloak)] -. JWKS public keys .-> GW
    IDP -. JWKS .-> P1
    GW -->|least request| S[agent Service]
    S --> P1[agent pod 1]
    S --> P2[agent pod 2]
    S --> P3[agent pod N]
    RL[(Redis<br/>shared counters)] --- GW
    P1 --> LLM[(Claude API<br/>or Bedrock, Vertex, Foundry)]
    P1 --> T[Tool APIs]
    PR[Prometheus] -->|scrape /metrics| P1
    PR --> AD[prometheus-adapter] --> HPA[HPA<br/>target 33 chats per pod]
    HPA -->|scale 3 to max| S
```

## Step 1: one container on your laptop

```bash
docker build -t agent-starter:local implementations
docker run --rm -p 8080:8080 --read-only --tmpfs /tmp \
  -e AGENT_MOCK=true -e AGENT_DOMAIN=airline agent-starter:local
curl -s localhost:8080/healthz
curl -s -X POST localhost:8080/chat -H 'content-type: application/json' \
  -d '{"session_id":"s1","message":"What is the baggage allowance?"}'
```

## Step 2: three replicas behind a load balancer (Docker Compose)

```bash
cd deploy/compose
cp .env.example .env            # then put a long random value in AUTH_HS256_SECRET
docker compose up --build -d
TOKEN=$(docker compose exec -T agent python -m agentcore.auth student1)
for i in 1 2 3 4 5 6; do
  curl -s -o /dev/null -D - -X POST localhost:8080/chat \
    -H "authorization: Bearer $TOKEN" -H 'content-type: application/json' \
    -d '{"session_id":"s1","message":"hello"}' | grep -i x-upstream
done                            # the answers come from three different containers
docker compose down
```

What to show students: requests without a token get `401`; one user who sends too fast gets `429` with
`Retry-After`, while another user is still served; `docker compose stop` drains open chats before exiting.

## Step 2b: all five domains, each from its own Dockerfile

```bash
cd deploy/compose
cp .env.example .env            # then put a long random value in AUTH_HS256_SECRET
docker compose -f docker-compose.domains.yml up --build -d
TOKEN=$(docker compose -f docker-compose.domains.yml exec -T banking python -m agentcore.auth student1)
curl -s -X POST localhost:8080/banking/chat -H "authorization: Bearer $TOKEN" \
  -d '{"session_id":"s1","message":"What is my balance?"}'
curl -s -X POST localhost:8080/airline/chat -H "authorization: Bearer $TOKEN" \
  -d '{"session_id":"s1","message":"What is the baggage allowance?"}'
docker compose -f docker-compose.domains.yml down
```

**Shared image or one per domain?** Both work and both are in the repo.

| | Shared image (`implementations/Dockerfile`) | One image per domain (`implementations/domains/<domain>/Dockerfile`) |
|---|---|---|
| What is inside | All five domains; `AGENT_DOMAIN` picks one at start | The shared core and one domain only; domain and limits are fixed |
| Releases | One build serves every domain | Each domain releases on its own schedule |
| Mistakes | A wrong `AGENT_DOMAIN` starts the wrong agent | Cannot start as another domain (it fails at start) |
| Security review | Every scan covers all domains | A healthcare audit sees only healthcare code |
| Good for | Classroom demos, small teams | Separate teams per domain, regulated domains |

## Step 3: a real Kubernetes cluster, no API key (kind, minikube or Docker Desktop)

```bash
docker build -t agent-starter:local implementations
kind load docker-image agent-starter:local                  # kind only
kubectl create namespace agent-demo
kubectl -n agent-demo create secret generic agent-dev-auth \
  --from-literal=hs256-secret="$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')"
kubectl apply -k deploy/k8s/overlays/demo-mock
kubectl -n agent-demo rollout status deploy/agent
kubectl -n agent-demo port-forward svc/agent 8080:80 &
TOKEN=$(kubectl -n agent-demo exec deploy/agent -- python -m agentcore.auth student1)
curl -s -X POST localhost:8080/chat -H "authorization: Bearer $TOKEN" \
  -H 'content-type: application/json' -d '{"session_id":"s1","message":"What is my balance?"}'
kubectl -n agent-demo get hpa,pdb,pods
```

## Step 4: production, one domain at a time

1. **Image.** Build in CI ([six images](ci/github-actions-ci.yml): the shared one and one per domain), scan them, push them to your registry, and set the name and tag in the overlay's `images:` block. Each domain overlay uses its own image, `ghcr.io/your-org/agent-<domain>`.
2. **Secrets.** Put the model API key in your secret manager and sync it with [`addons/external-secret.yaml`](k8s/addons/external-secret.yaml).
   Prefer workload identity (IRSA on EKS, Workload Identity on GKE and AKS) when you call Claude through Bedrock, Vertex AI or Foundry, so there is no key at all.
3. **Identity.** Register an API ("audience" `agent-api`) and a `agent:chat` scope in your identity provider, then put its issuer and JWKS address in the overlay and in [`gateway/security-policy.yaml`](k8s/gateway/security-policy.yaml).
4. **Metrics.** Install Prometheus and prometheus-adapter with [`addons/prometheus-adapter-rules.yaml`](k8s/addons/prometheus-adapter-rules.yaml), so the HPA can read `agent_inflight_requests`.
5. **Gateway.** Install Envoy Gateway with its global rate limit service backed by Redis, label the agent namespaces with `agents.example.com/expose=true`, then `kubectl apply -k deploy/k8s/gateway`.
6. **Agent.** `kubectl apply -k deploy/k8s/overlays/<domain>`.
7. **Prove it.** Run a load test at 2x the planned peak (k6 or Locust) with the mock model first, then a short one against the real model, and watch the HPA, p95 latency, 429s and the provider's token usage.

## Growing from 1M to 2M and 5M requests a day

```bash
python3 tools/capacity_calculator.py --growth            # all five domains
python3 tools/capacity_calculator.py --growth banking    # one domain
```

The overlays are sized for 1M a day. The comment at the top of each overlay gives the `minReplicas` and
`maxReplicas` for 2M and 5M. Pods are the easy part; the full checklist for each step is in
[Production readiness, section 9](../00-reference-architecture/05-production-readiness.md#9-growing-from-1m-to-2m-and-5m-requests-a-day).

## Checking the files without a cluster

```bash
python3 tools/check_deploy.py                              # YAML parses, files exist, settings match the code
kubectl kustomize deploy/k8s/overlays/banking | less        # if you have kubectl
```
