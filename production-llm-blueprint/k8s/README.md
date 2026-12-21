# Kubernetes: overlays per cloud

These overlays deploy Brightly Bank by combining what the repository already has with what each cloud
needs. Nothing about the agent or the model tier is copied: they are pulled in as Kustomize resources.

| Folder | What it adds |
|---|---|
| `overlays/aws`, `overlays/azure`, `overlays/gcp` | The agent tier ([`deploy/k8s/overlays/banking`](../../deploy/k8s/overlays/banking/kustomization.yaml)), the model tier ([`problem-to-production/deploy/k8s`](../../problem-to-production/deploy/k8s/kustomization.yaml)), the platform below, and per cloud: images in your registry, `LLM_PROVIDER` and model ids, the secret store, workload identity (Azure), the GPU NodePool (AWS) |
| `components/cloud-common` | Both namespaces join the Istio ambient mesh; vLLM runs on the `workload=gpu` pool |
| `components/agent-workload-identity` | AWS and Google Cloud: no API key for the agent, it calls Claude with its workload identity |
| `platform/` | Kyverno policies (signed images, no `:latest`, resources), mTLS STRICT and the vLLM AuthorizationPolicy, HBONE NetworkPolicies, KEDA ScaledObject and PodMonitor for vLLM, the vLLM API key from the vault |
| `argocd/` | One Argo CD Application per cloud (GitOps, step 13) |
| `load-test/k6-banking.js` | Step load to 1.5 times peak (step 14) |

```bash
kustomize build overlays/aws                                   # read what would be applied
python3 ../tools/check_manifests.py                            # the blueprint's rules on all three
python3 ../tools/check_manifests.py --kubeconform              # plus schema checks (as CI does)
```

The overlays need the add-ons from [step 06](../blueprint/06-platform-add-ons.md) and contain
placeholders you must replace (account ids, project ids, client ids, image digests): `check_manifests.py`
lists them as NOTE. Render-checked and schema-checked here; not applied to a cluster by the course checks.
