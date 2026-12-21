# Step 07: Identity: sign-in and permissions

[Blueprint](../README.md) · previous: [06 Add-ons](06-platform-add-ons.md) · next: [08 Zero trust](08-zero-trust-and-supply-chain.md)

**Goal:** know who every request comes from (authentication), decide in code what each one may do
(authorization), and give every workload its own cloud identity with no keys.

## Why

An LLM agent turns words into actions. If the model could decide who may move money, one clever prompt
would be enough. So the rule is: **the model proposes, code decides**. The token proves who the customer
is; a policy in code, not in the prompt, decides each tool call.

Three kinds of identity meet here:

| Who | How they prove it | Where it is checked |
|---|---|---|
| Customers | OIDC sign-in with the bank's identity provider (authorization code flow with PKCE); a short-lived access token with scopes | The gateway, then again in the agent pod |
| Staff and admins | Single sign-on with the company directory, MFA | The cloud console, `kubectl` (EKS access entries, Entra ID for AKS, IAM for GKE) |
| Workloads (pods, pipelines) | A token the platform issues to that pod or job (workload identity, OIDC) | The cloud's IAM, per call |

## Do it

### Customers: authentication

Register an API in your identity provider with the audience `agent-api` and a scope `agent:chat`
(and `accounts:read`, `payments:write` for the tools). Put its issuer and JWKS address in two places:

- the gateway: `deploy/k8s/gateway/security-policy.yaml` (Envoy Gateway checks the token first);
- the agent: `AUTH_ISSUER`, `AUTH_JWKS_URL`, `AUTH_AUDIENCE` in `deploy/k8s/base/kustomization.yaml`.

Checking twice is deliberate: a pod that trusts the gateway alone is open to anything that reaches it
some other way. Lab 3's `token_valid` shows the claim checks that the agent's `agentcore/auth.py` does after
the signature check: issuer, audience, expiry, not-before, with a little leeway for clock skew.

| Customer identity product | AWS | Azure | Google Cloud |
|---|---|---|---|
| Managed option | Amazon Cognito | Microsoft Entra External ID | Identity Platform |
| Common in banks | The bank's own CIAM (Keycloak, Okta, Ping and others) with a FAPI profile | Same | Same |

### Customers: authorization

Lab 3's `authorize` is the policy: an action must be known (deny by default), the token must carry the
action's scope, the account must be the customer's own (the `sub` claim, never a name the model read in
the chat), amounts must be under the limit, and risky actions need a second factor (`amr` contains `mfa`)
or the agent asks for step-up. In the starter agent the same idea lives in tool levels and
`agentcore/policy.py`.

```bash
cd production-llm-blueprint/labs && python3 lab03_authn_authz.py && python3 check.py lab03
```

### Workloads: no keys

| | AWS | Azure | Google Cloud |
|---|---|---|---|
| Mechanism | EKS Pod Identity | Entra Workload ID | Workload Identity Federation for GKE |
| Terraform | `aws_eks_pod_identity_association` per service account (`identity.tf`) | A managed identity and a federated credential per service account | IAM bindings to `principal://.../ns/<ns>/sa/<sa>` |
| In Kubernetes | Nothing to add | Service account annotation `azure.workload.identity/client-id`, pod label `azure.workload.identity/use: "true"` (the Azure overlay adds both) | Nothing to add |
| The agent may | `bedrock-mantle:CreateInference`, `bedrock:ApplyGuardrail` on one guardrail | Cognitive Services User on Content Safety and the Foundry resource | `roles/aiplatform.user`, `roles/modelarmor.user` |

The vLLM pod may only read model weights, and External Secrets may only read its secrets. Nothing gets
"admin" or a wildcard it does not need.

## Check it worked

```bash
# A request without a token is refused at the gateway (401), and one without the scope by the pod (403).
curl -s -o /dev/null -w '%{http_code}\n' https://agent.example.com/chat -d '{}'
# The agent pod has no cloud keys in its environment:
kubectl -n agent-banking exec deploy/agent -- env | grep -iE 'secret|access_key' || echo "no keys"
```

## Common mistakes

- **Letting the model pick the account.** "Show me the balance of account 123" must still read only the
  signed-in customer's accounts.
- **Checking the signature but not the audience.** A valid token for another API of the same company is
  then accepted.
- **One workload identity for everything.** If the agent and vLLM share a role, a bug in either reaches both.

## Best-practice checklist

- [ ] OIDC with PKCE for customers; short-lived access tokens with scopes
- [ ] Tokens checked at the gateway and again in the pod (issuer, audience, expiry, scope)
- [ ] Every tool call decided by code: deny by default, owner check, limits, step-up for risky actions
- [ ] One workload identity per service account, least privilege, no keys anywhere
- [ ] Staff access through SSO with MFA; admin rights listed, not implied
