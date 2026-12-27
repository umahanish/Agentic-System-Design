# Lab 7: Deploy to Google Cloud, AWS or Azure

[Beginner labs](README.md) · previous: [Lab 6 Infrastructure pipeline](lab-6-infra-pipeline.md) · back to the [Blueprint](../README.md)

**Goal:** the app from lab 4 runs on Kubernetes: first on a free cluster on your laptop (part A), then
on your cloud cluster from lab 6 (part B), then everything is removed (part C).
**Time:** 60 minutes. **Cost:** part A is free; part B costs money while the cluster exists (lab 6).

## Docker Compose and Kubernetes, side by side

The files in [`app/k8s/base/`](app/k8s/base/) describe the same five parts as `compose.yaml`, with the
same names, so the agent's settings do not change:

| In `compose.yaml` | In Kubernetes | File |
|---|---|---|
| service `db` + volume `db-data` | StatefulSet `db` with a 2 GB disk, Service `db` | [`db.yaml`](app/k8s/base/db.yaml) |
| service `model` | Deployment `model`, Service `model` | [`model.yaml`](app/k8s/base/model.yaml) |
| service `mcp-tools` | Deployment `mcp-tools`, Service `mcp-tools` | [`mcp-tools.yaml`](app/k8s/base/mcp-tools.yaml) |
| service `agent` | Deployment `agent`, Service `agent` | [`agent.yaml`](app/k8s/base/agent.yaml) |
| service `ui`, port 3000 | Deployment `ui`, Service `ui` (reach it with `port-forward`) | [`ui.yaml`](app/k8s/base/ui.yaml) |
| `--profile schedules` | CronJob `daily-summary`, every day at 05:00 UTC | [`daily-summary-cronjob.yaml`](app/k8s/base/daily-summary-cronjob.yaml) |
| `POSTGRES_PASSWORD` in `.env` | Secret `db-credentials`, which you create (never in Git) | step A3 / B4 |
| internal `backend` network | NetworkPolicies: only the agent may reach the database, model and MCP server | [`network-policies.yaml`](app/k8s/base/network-policies.yaml) |

Every pod runs as a normal user on a read-only file system with no extra rights; the namespace enforces
Kubernetes' **restricted** Pod Security level, so a pod that tries to run as root is refused.

The **overlays** say where the images come from: [`overlays/kind`](app/k8s/overlays/kind/) uses the images
you built on your laptop, [`overlays/kind-offline`](app/k8s/overlays/kind-offline/) the same without the
model download, and [`overlays/cloud`](app/k8s/overlays/cloud/) the images your pipelines published to `ghcr.io` in lab 5.

## Part A: rehearse on your laptop with kind (free)

kind runs a whole Kubernetes cluster inside Docker. Mistakes cost nothing here.

**A1. Install kind** (and kubectl, if lab 6 did not):

| | Windows | Mac | Linux |
|---|---|---|---|
| kind | `winget install Kubernetes.kind` | `brew install kind` | [kind.sigs.k8s.io/docs/user/quick-start](https://kind.sigs.k8s.io/docs/user/quick-start/#installation) |
| kubectl | `winget install Kubernetes.kubectl` | `brew install kubectl` | [kubernetes.io/docs/tasks/tools](https://kubernetes.io/docs/tasks/tools/) |

**A2. Create a cluster and copy your images into it** (from the `app` folder; Docker must be running):

```bash
kind create cluster --name labs
kubectl get nodes
```

Expected: `labs-control-plane   Ready   control-plane`. Then copy the images from lab 3 into the cluster
(kind cannot see your laptop's images otherwise):

```bash
kind load docker-image coding-agent-ui:local coding-agent:local coding-agent-db:local coding-agent-mcp:local --name labs
kind load docker-image coding-helper-model:local --name labs
```

Skip the second line if you did not build the model image; you will use the offline overlay in A4.

**A3. Create the namespace and the database password Secret:**

Windows (PowerShell):

```powershell
kubectl create namespace coding-agent
$pw = -join ((48..57) + (97..102) | Get-Random -Count 32 | ForEach-Object {[char]$_})
kubectl -n coding-agent create secret generic db-credentials --from-literal=password=$pw
```

Mac/Linux:

```bash
kubectl create namespace coding-agent
kubectl -n coding-agent create secret generic db-credentials --from-literal=password="$(openssl rand -hex 16)"
```

Expected: `namespace/coding-agent created` and `secret/db-credentials created`.

**A4. Deploy, and wait until every pod is ready:**

```bash
kubectl apply -k k8s/overlays/kind               # or k8s/overlays/kind-offline without the model image
kubectl -n coding-agent get pods --watch
```

Expected after one or two minutes (Ctrl+C to stop watching): `agent`, `db-0`, `mcp-tools`, `model` and
`ui` each `1/1   Running`.

**A5. Open the app and run the smoke test.** In a second terminal, keep this running:

```bash
kubectl -n coding-agent port-forward svc/ui 3000:8080
```

Then, in the first terminal (virtual environment active), test through the UI's address. `--api` goes
through nginx's `/api/` because only the UI is forwarded:

```bash
python smoke_test.py --ui http://localhost:3000 --api http://localhost:3000/api
```

Expected: `10 of 10 checks passed`. Open http://localhost:3000 too: the **Connections** box is green.

**A6. Try what Kubernetes adds:**

```bash
kubectl -n coding-agent delete pod -l app=agent          # Kubernetes starts a new one by itself
kubectl -n coding-agent get pods
kubectl -n coding-agent logs deploy/agent                 # the agent's log lines
kubectl -n coding-agent create job summary-now --from=cronjob/daily-summary
kubectl -n coding-agent logs job/summary-now              # Daily summary ... messages ...
```

**A7. Remove the rehearsal cluster:** `kind delete cluster --name labs`

## Part B: deploy to your cloud cluster

Before you start: lab 5 published five **public** images, and lab 6 built your cluster.

**B1. Check your images exist.** Your GitHub profile > **Packages**: `coding-helper-model` (tag `1.0.0`),
`coding-agent`, `coding-agent-ui`, `coding-agent-mcp` and `coding-agent-db` (tag `main`), all **Public**.

**B2. Connect kubectl to the cluster.** Copy the command from the summary of the lab 6 apply run. It
looks like one of these:

```bash
gcloud container clusters get-credentials brightly-llm-dev --region me-central1 --project YOUR-PROJECT-ID   # Google Cloud
aws eks update-kubeconfig --name brightly-llm-dev --region me-central-1                                      # AWS
az aks get-credentials --resource-group brightly-llm-dev-rg --name brightly-llm-dev-aks && kubelogin convert-kubeconfig -l azurecli   # Azure
```

Then check: `kubectl get nodes` lists one or more nodes `Ready`. (Azure and Google Cloud ask you to sign
in the first time.)

**B3. Point the cloud overlay at your images.** Replace `your-github-user` with your GitHub user name in
**lower case** (from the `app` folder):

Windows (PowerShell):

```powershell
$me = "your-name-here"
(Get-Content k8s\overlays\cloud\kustomization.yaml) -replace 'your-github-user', $me | Set-Content k8s\overlays\cloud\kustomization.yaml
```

Mac/Linux:

```bash
me=your-name-here
sed -i.bak "s/your-github-user/$me/g" k8s/overlays/cloud/kustomization.yaml && rm k8s/overlays/cloud/kustomization.yaml.bak
```

Check what will be applied: `kubectl kustomize k8s/overlays/cloud | grep image:` shows five
`ghcr.io/<you>/...` images. If you published a newer model in lab 5 (for example `1.0.1`), put that tag
on the `coding-helper-model` line.

**B4. AWS only: add a disk type.** EKS Auto Mode has no default disk type, so the database's disk would
wait forever: `kubectl apply -f k8s/extras/aws-storageclass.yaml`. Skip this on Google Cloud and Azure.

**B5. Create the namespace and Secret** exactly as in step A3, then **deploy:**

```bash
kubectl apply -k k8s/overlays/cloud
kubectl -n coding-agent get pods --watch
```

Expected after two to five minutes (the nodes download the images, the model image is about 1.5 GB):
five pods `1/1 Running`. If the cluster has to add a node first, a pod shows `Pending` for a few
minutes: that is the autoscaler at work.

**B6. Open the app and run the smoke test,** the same way as on your laptop:

```bash
kubectl -n coding-agent port-forward svc/ui 3000:8080
python smoke_test.py --ui http://localhost:3000 --api http://localhost:3000/api
```

Expected: `10 of 10 checks passed`: the same test, now against the cloud. The app has no public address;
only you, through your `kubectl` sign-in, can reach it. (To give it a public address you would add a
gateway with TLS and sign-in: [blueprint step 06](../blueprint/06-platform-add-ons.md) and
[step 07](../blueprint/07-identity.md).)

## Part C: remove everything (every session)

**C1. Delete the app,** so its disk is removed before the cluster:

```bash
kubectl delete -k k8s/overlays/cloud
kubectl -n coding-agent get pvc          # wait until: No resources found
kubectl delete namespace coding-agent
```

**C2. Remove the cluster:** run the lab 6 pipeline with action **destroy** ([lab 6, step 8](lab-6-infra-pipeline.md#step-8-remove-the-cluster-do-this-at-the-end-of-every-session)).

**C3. Check the bill stopped.** The next day, your cloud's billing page shows no new spend for the
cluster. The full checklist per cloud is in [blueprint step 16](../blueprint/16-go-live-and-teardown.md#teardown).

## Check it worked

- [ ] Part A: the smoke test passed 10 of 10 on kind.
- [ ] Part B: the smoke test passed 10 of 10 on your cloud cluster.
- [ ] Part C: the destroy run is green, and the cloud console shows no cluster.

## If it fails

Start with these three commands; they explain almost every problem:

```bash
kubectl -n coding-agent get pods
kubectl -n coding-agent describe pod <the pod that is not Running>     # read Events at the bottom
kubectl -n coding-agent logs <the pod>
```

| What you see | What it means and what to do |
|---|---|
| `CreateContainerConfigError`, event `secret "db-credentials" not found` | Step A3 / B5 was skipped. Create the Secret; the pods start by themselves |
| `ErrImagePull` / `ImagePullBackOff` on kind | The image was not loaded: step A2 (`kind load docker-image ...`) |
| `ErrImagePull` in the cloud, `403` or `denied` | The package is not public (lab 5, step 5), or the user name in step B3 is wrong or not lower case |
| `ErrImagePull`, `manifest unknown` | That tag does not exist: check the tags under **Packages** (the model's tag is its `VERSION`) |
| `Pending`, event `Insufficient memory` or `Insufficient cpu` | kind: give Docker more memory (lab 0), or use `overlays/kind-offline`. Cloud: wait for the autoscaler to add a node (up to 5 minutes) |
| `db-0` `Pending`, event `unbound immediate PersistentVolumeClaims` | No default disk type: on AWS, step B4 |
| `violates PodSecurity "restricted"` | Someone changed a security setting in the YAML; undo it (`git diff k8s/`) |
| Smoke test: `FAIL 3. agent -> model ... has no model called coding-helper` | You deployed the plain Ollama image with the real model settings; use the image from lab 5 (cloud) or the `kind-offline` overlay |
| `Unable to connect to the server` / `i/o timeout` from kubectl in the cloud | Your IP address changed since lab 6. Update `api_authorized_cidrs` / `api_public_cidrs` in `TF_VARS_<CLOUD>` and run the lab 6 apply again |
| `port-forward` stops with `lost connection to pod` | The pod restarted; run the port-forward again |

## What you learned

- The same images and the same smoke test work in Docker Compose, on kind and in the cloud.
- Kubernetes adds self-healing, disks that outlive pods, schedules, and rules on who may talk to whom.
- Always rehearse locally, deploy, test, and tear down the same day.

**Where to go next:** the [Production LLM Blueprint](../README.md) turns this small setup into a production
one, step by step: GitOps with Argo CD instead of `kubectl apply` ([step 13](../blueprint/13-pipelines.md)),
signed images ([step 08](../blueprint/08-zero-trust-and-supply-chain.md)), a GPU model server with vLLM
([step 09](../blueprint/09-model-serving.md)), guardrails ([step 10](../blueprint/10-guardrails.md)) and
scaling to 1 million users ([step 14](../blueprint/14-scaling-to-1m-users.md)).
