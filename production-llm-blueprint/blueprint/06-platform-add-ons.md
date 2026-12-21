# Step 06: Platform add-ons

[Blueprint](../README.md) · previous: [05 Cluster](05-kubernetes-cluster.md) · next: [07 Identity](07-identity.md)

**Goal:** install the shared services that every later step relies on, from their official Helm charts,
each pinned to a version you tested.

## What to install, and why

| Add-on | Why the blueprint needs it | Used in step | Helm repository (official) |
|---|---|---|---|
| cert-manager | Issues and renews TLS certificates inside the cluster (Prometheus, KEDA, Grafana) | 06, 14 | `https://charts.jetstack.io` |
| Envoy Gateway | HTTPS, token checks at the edge, shared per-user rate limits | 07, 14 | `oci://docker.io/envoyproxy/gateway-helm` |
| Istio (ambient mode) | Mutual TLS and workload identity between pods, without sidecars | 08 | `https://blob.istio.io/istio-release/charts`, or `istioctl install --set profile=ambient` |
| Kyverno | Admission policies: signed images only, no `:latest`, resources required | 08 | `https://kyverno.github.io/kyverno/` |
| External Secrets Operator | Copies secrets from the cloud's vault into Kubernetes Secrets | 08 | `https://charts.external-secrets.io` |
| KEDA | Scales vLLM on its queue, not on CPU | 14 | `https://kedacore.github.io/charts` |
| prometheus-adapter | Gives the agent's HPA its turns-in-flight metric | 14 | `https://prometheus-community.github.io/helm-charts` |
| kube-prometheus-stack | Prometheus, Alertmanager, Grafana; metrics for KEDA and SLOs | 14, 15 | `https://prometheus-community.github.io/helm-charts` |
| Argo CD | GitOps: the cluster follows Git | 13 | `https://argoproj.github.io/argo-helm` |
| NVIDIA device plugin | Makes GPUs schedulable (AKS only; EKS Auto Mode and GKE include it) | 05 | `https://nvidia.github.io/k8s-device-plugin` |

Each cloud also offers managed versions of some of these (for example the AWS Load Balancer Controller
in Auto Mode, GKE Gateway, Azure Monitor managed Prometheus). The blueprint uses the portable ones so the
three clouds stay the same; swapping one for the managed version is a fine ADR.

## Do it

Every chart is pinned in [`k8s/platform/addons.yaml`](../k8s/platform/addons.yaml), in install order.
Later add-ons use earlier ones: cert-manager first, then the platform's certificates, then the
monitoring stack (KEDA and the SLOs read its Prometheus), External Secrets, Kyverno, Istio ambient,
KEDA, Envoy Gateway and Argo CD. Print the exact commands for
your cluster and run them:

```bash
python3 production-llm-blueprint/tools/addons.py --cloud eks      # or aks, gke
```

| Add-on | Chart | Pinned version (21 December 2026) |
|---|---|---|
| cert-manager | `jetstack/cert-manager` | v1.19.2 |
| kube-prometheus-stack | `prometheus-community/kube-prometheus-stack` | 80.0.0 |
| prometheus-adapter | `prometheus-community/prometheus-adapter` | 5.2.0 |
| External Secrets Operator | `external-secrets/external-secrets` | 2.15.0 |
| Kyverno | `kyverno/kyverno` | 3.10.0 |
| Istio ambient | `istio/base`, `istio/istiod`, `istio/cni`, `istio/ztunnel` | 1.32.2 |
| KEDA | `kedacore/keda` | 2.21.2 |
| Envoy Gateway | `oci://docker.io/envoyproxy/gateway-helm` | v1.9.1 |
| Argo CD | `argo/argo-cd` | 9.1.0 |
| NVIDIA device plugin (AKS only) | `nvdp/nvidia-device-plugin` | 0.19.2 |

The names matter to later steps: release `kube-prometheus-stack` in namespace `monitoring` (the
PodMonitor and KEDA find Prometheus by them), release `external-secrets` in namespace `external-secrets`
(the Terraform trusts exactly that service account), release `envoy-gateway` (step 16 removes it), and
namespace `argocd`. On GKE, `--cloud gke` adds `global.platform=gke` to the Istio `cni` install, as
Istio's platform prerequisites ask; read that page too for the `ResourceQuota` GKE needs in any other
namespace that runs node-critical pods.

### TLS inside the cluster

Prometheus holds every metric of the platform, and KEDA's scaling decisions depend on what it answers,
so nothing should read it in plain text or from an impostor. The blueprint gives the cluster its own
certificate authority and serves Prometheus over HTTPS:

1. cert-manager creates a private CA (`k8s/platform/tls/platform-ca.yaml`) and issues short-lived
   certificates from it, renewed on their own 15 days before they expire.
2. Prometheus serves HTTPS with its certificate, and scrapes itself over HTTPS
   (`k8s/platform/monitoring/kube-prometheus-stack-values.yaml`).
3. Grafana's data source, KEDA's trigger (`ClusterTriggerAuthentication prometheus-tls`) and
   prometheus-adapter (`k8s/platform/monitoring/prometheus-adapter-values.yaml`) all check Prometheus's
   certificate against the CA, and present client certificates of their own.

The Istio mesh from step 08 already encrypts this traffic between pods. TLS in the application is the
second layer: it still holds if a namespace leaves the mesh, and the identity check is in the app, not
only in the network. In a company, replace the self-signed root with your enterprise CA or a cloud CA
service; nothing else changes.

**Tested so far:** the certificates render and pass the schema check, and CI renders the
kube-prometheus-stack chart with these values and checks that HTTPS and the certificate appear in it.
The whole chain has not run on a live cluster yet. After the install, check it with
`kubectl get certificate -A` (all `READY True`) and step 14's `kubectl get scaledobject -n model-serving`
(`READY True`, no TLS errors in `kubectl logs -n keda deploy/keda-operator`).

**Why pinned versions:** a chart without `--version` installs whatever is newest that day, so two
clusters built a week apart differ and an upgrade happens without anyone deciding it. The course's CI
checks that every pinned version exists in its official repository (`addons.py --check`), but it does not
install them: run them in dev first, then move the pin in a pull request like any other change. A bot such
as Renovate or Dependabot can open those pull requests for you.

On Azure, the External Secrets service account also needs the label and client-id annotation for Entra
Workload ID (the client id is in `terraform output workload_client_ids`).

## Check it worked

```bash
kubectl get pods -A | grep -vE 'Running|Completed'            # nothing left starting or failing
kubectl get crd | grep -E 'cert-manager|kyverno|keda|external-secrets|istio|argoproj|monitoring.coreos'
kubectl get clustersecretstore,clusterpolicy                  # after step 08's overlay is applied
```

## Common mistakes

- **Unpinned charts.** `helm install` without `--version` takes whatever is newest that day, and two
  clusters built a week apart differ. Change a version in `addons.yaml`, never on the command line.
- **Installing the policies before the controllers.** Kubernetes rejects a `ClusterPolicy` or a
  `ScaledObject` whose CRD does not exist yet.
- **Installing kube-prometheus-stack before the certificates are ready.** Prometheus waits for the
  `prometheus-tls` secret. Apply `k8s/platform/tls` and wait for `READY True` first.
- **Kyverno in Enforce mode on day one with a typo in the signer subject.** Nothing starts. Start a new
  policy in `Audit`, read the reports, then switch to `Enforce`.

## Best-practice checklist

- [ ] Every chart pinned, and the versions written in Git
- [ ] Add-ons installed by Argo CD from Git once it runs (one more Application per add-on)
- [ ] Each add-on with its own namespace and service account; cloud rights only through workload identity
- [ ] Upgrades of add-ons tested in dev first, like any other change
