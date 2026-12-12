# Glossary

| Term | Meaning |
|---|---|
| Agent | A program where a model decides the next action in a loop, using tools, until a goal is met or a limit is reached |
| Admission control | Deciding which requests enter the system under overload, usually by priority |
| Batch API | Asynchronous model processing at lower cost for work nobody waits on |
| BAA | Business associate agreement: HIPAA contract required before a vendor handles PHI |
| Bulkhead | Isolating capacity per workload so one workload's overload cannot starve another |
| CDC | Change data capture: streaming every change in a database to other systems |
| Circuit breaker | Stops calling a failing dependency for a while, then probes for recovery |
| Claude Agent SDK | Anthropic's agent harness (the Claude Code agent loop) packaged as a library, with tools, sub-agents, hooks and MCP support |
| Concurrency | Number of requests in flight at the same time; peak RPS x latency (Little's law) |
| FHIR | Fast Healthcare Interoperability Resources: the standard API for health data |
| FNOL | First notice of loss: the first report of an insurance claim |
| Grounding | Making sure every claim in an answer is supported by a cited source or tool result |
| Guardrail | A check that blocks, modifies or escalates inputs, actions or outputs |
| HITL | Human in the loop: a person approves or decides at defined points |
| HLD / LLD | High-level design (components and flows) / low-level design (interfaces, data, algorithms) |
| Idempotency key | A unique key that makes retrying a write safe (the write happens once) |
| Indirect prompt injection | Instructions hidden in content the agent reads (documents, emails, reviews) rather than typed by the user |
| IROPS | Irregular operations: airline disruptions such as storms and ground stops |
| Little's law | Average items in a system = arrival rate x average time in system |
| MCP | Model Context Protocol: an open standard for exposing tools and data to models |
| Model gateway | A single internal service through which all model calls pass, adding routing, budgets, metering and fallback |
| Model router | Chooses which model tier and agent should handle a request |
| PAN | Primary account number: the card number |
| PHI | Protected health information under HIPAA |
| PNR | Passenger name record: an airline booking |
| Prompt caching | Reusing a stable prompt prefix across requests at reduced cost and latency |
| RAG | Retrieval-augmented generation: retrieving relevant documents and giving them to the model as context |
| SCA | Strong customer authentication: two independent factors, with the amount and payee bound to the approval |
| Semantic cache | A cache keyed by the meaning of a question (embedding similarity) instead of its exact text |
| SLO / SLI | Service level objective / indicator: the target and the measured metric |
| Step budget | Maximum number of model calls or tool calls an agent may make in one turn |
| Token exchange | OAuth 2.0 mechanism (RFC 8693) for obtaining a downscoped token to act on behalf of a user |
| WORM | Write once, read many: storage that prevents modification, used for audit logs |
| Access token | Short-lived OAuth 2.0 token (usually a JWT) that an app sends to an API; the API checks its signature, issuer, audience, expiry and scope |
| CIAM | Customer identity and access management: sign-in for customers rather than staff (Auth0, Cognito, Keycloak) |
| DPoP | Demonstrating proof of possession: binds a token to a key the client holds, so a stolen token alone is useless |
| FAPI 2.0 | Financial-grade API security profile of OAuth 2.0 used by banks and open banking |
| HPA | Horizontal Pod Autoscaler: Kubernetes adds or removes pods based on a metric |
| ID token | OIDC token that says who signed in; read by the app only, never sent to APIs |
| JWKS | JSON Web Key Set: the identity provider's public keys, used to check token signatures |
| JWT | JSON Web Token: a signed JSON document used for ID and access tokens |
| Kustomize | Tool built into kubectl that layers per-environment changes (overlays) on shared Kubernetes files (base) |
| OAuth 2.0 | Standard for delegated authorization: how an app gets an access token to call an API for a user |
| OIDC | OpenID Connect: identity layer on OAuth 2.0 that adds the ID token, used for single sign-on |
| PKCE | Proof Key for Code Exchange: protects the authorization code flow from code interception; required in OAuth 2.1 |
| Refresh token | Long-lived token used only with the identity provider to get new access tokens; rotate it on every use |
| Scope | A named permission inside a token, such as `agent:chat` |
| SSO | Single sign-on: one sign-in at an identity provider gives access to many apps |
| Token bucket | Rate-limit method: a bucket refills at a steady rate and each request takes one token, allowing short bursts |
