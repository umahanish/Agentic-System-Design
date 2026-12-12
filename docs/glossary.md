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
