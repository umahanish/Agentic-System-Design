# Step 08: Zero trust and supply chain

[Blueprint](../README.md) · previous: [07 Identity](07-identity.md) · next: [09 Model serving](09-model-serving.md)

**Goal:** no connection is trusted because of where it comes from, only signed images run, and secrets
live in the cloud's vault.

## Why

"Inside the cluster" is not a safe place: a compromised dependency, a debug pod left running or a
mistaken policy all start from inside. Zero trust means every call proves who it is and is checked
against an explicit allow list, every time. For an LLM system this matters more than usual: the model
tier receives card numbers, and the agent can move money.

## The four controls

| Control | What it stops | File |
|---|---|---|
| **Default-deny network** | A pod reaching a service nobody planned for | `problem-to-production/deploy/k8s/networkpolicy.yaml`, `deploy/k8s/base/networkpolicy.yaml`, `k8s/platform/mesh/allow-hbone.yaml` |
| **Mutual TLS with workload identities** | A call whose sender cannot prove who it is; traffic read on the wire | `k8s/platform/mesh/peer-authentication.yaml` (mesh-wide STRICT), `model-serving-authorization.yaml` (only the agent's identity may call vLLM) |
| **Signed images only** | Code that did not come from your pipeline, even with a stolen registry password | `k8s/platform/policies/require-signed-images.yaml` (Kyverno, Sigstore keyless) |
| **Secrets from the vault** | Keys in Git, in images or in plain Kubernetes manifests | `k8s/platform/secrets/vllm-api-key.yaml` and each overlay's `secret-store.yaml` (External Secrets) |

Network policy and mTLS are both needed: the network policy decides which pods may connect, the mesh
decides which proven identity may call. In Istio ambient mode, meshed traffic arrives on port 15008
(the HBONE tunnel), which is why `allow-hbone.yaml` opens that port between exactly the two namespaces.

## Do it

1. Apply the overlay for your cloud (step 13 makes Argo CD do it from Git; the first time you can do it
   by hand):

   ```bash
   kustomize build production-llm-blueprint/k8s/overlays/aws | kubectl apply --server-side -f -
   ```

2. Set the signer in `require-signed-images.yaml` to your fork's workflow:
   `https://github.com/<you>/<fork>/.github/workflows/app-deploy.yml@refs/heads/main`. Start the policy in
   `Audit` mode, check the reports (`kubectl get policyreport -A`), then set `Enforce`.
3. Put the vLLM API key in the vault once, from your terminal, so it never appears in state or Git:

   | AWS | Azure | Google Cloud |
   |---|---|---|
   | `aws secretsmanager put-secret-value --secret-id brightly-llm-dev/vllm-api-key --secret-string "$(openssl rand -hex 32)"` | `az keyvault secret set --vault-name <vault> --name vllm-api-key --value "$(openssl rand -hex 32)"` | `printf '%s' "$(openssl rand -hex 32)" \| gcloud secrets versions add brightly-llm-dev-vllm-api-key --data-file=-` |

4. On Google Cloud, Binary Authorization is on in the cluster (`PROJECT_SINGLETON_POLICY_ENFORCE`).
   Write its policy to require an attestation from your pipeline, or set it to dry run while you learn.
5. Run lab 4: it shows why a policy "learned" from traffic must be reviewed by a person.

## Check it worked

```bash
# An unsigned image is refused at admission:
kubectl -n agent-banking run unsigned --image=nginx:1.27 --restart=Never     # denied by require-signed-images
# A pod outside the agent's identity cannot reach the model:
kubectl -n default run probe --image=curlimages/curl:8.11.1 --restart=Never -- \
  curl -s -m 5 http://vllm.model-serving.svc:8000/health; kubectl logs probe   # times out or 403
kubectl get externalsecret -A                                                  # SecretSynced = True
```

## Common mistakes

- **mTLS in PERMISSIVE mode for ever.** Permissive accepts plain text too. Move to STRICT once every
  namespace is in the mesh.
- **Allowing all egress on 443.** The agent's policy allows HTTPS out so it can reach the model API and
  the identity provider; in production put an egress gateway or firewall with an allow-list in front.
- **Signing by tag.** Sign and deploy by digest (`@sha256:...`); Kyverno's `mutateDigest` rewrites tags to
  digests so what was verified is what runs.
- **Secrets in Terraform.** A secret value in a `.tf` file or a variable ends up in the state file.

## Best-practice checklist

- [ ] Default-deny NetworkPolicy in every app namespace, then explicit allows
- [ ] mTLS STRICT, and AuthorizationPolicy per sensitive service by workload identity
- [ ] Only images signed by your pipeline run; deploy by digest; SBOM and provenance attached
- [ ] Secrets only in the vault, synced by External Secrets, rotated without a redeploy
- [ ] The Kubernetes API, the registry and the vault reachable only privately in prod
