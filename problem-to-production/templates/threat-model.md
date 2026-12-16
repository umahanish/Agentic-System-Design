# Threat model: <name>

> Stages 3 and 5. Walk each trust boundary with STRIDE, then check the result against both OWASP lists.
> Every threat gets a control and a test.

## Trust boundaries

| ID | Boundary | From | To | What crosses it |
|---|---|---|---|---|
| B1 | Internet to edge | Customer | Edge | Messages, tokens |
| B2 | Agent to tools | Agent | Tool gateway | Tool calls |
| B3 | Agent to models | Agent | Model router | Prompts, possibly personal data |
| B4 | Tools to core systems | Tool servers | Core banking | Transactions |
| B5 | Content into context | Documents, tool results, memory | Model | Untrusted text |

## STRIDE per boundary

| ID | Boundary | STRIDE | Threat | Control | Test | Owner |
|---|---|---|---|---|---|---|
| T-01 | | | | | | |

STRIDE: Spoofing, Tampering, Repudiation, Information disclosure, Denial of service, Elevation of privilege.

## OWASP Top 10 for LLM Applications (2025)

| ID | Risk | Applies? | Our threats | Controls |
|---|---|---|---|---|
| LLM01 | Prompt Injection | | | |
| LLM02 | Sensitive Information Disclosure | | | |
| LLM03 | Supply Chain | | | |
| LLM04 | Data and Model Poisoning | | | |
| LLM05 | Improper Output Handling | | | |
| LLM06 | Excessive Agency | | | |
| LLM07 | System Prompt Leakage | | | |
| LLM08 | Vector and Embedding Weaknesses | | | |
| LLM09 | Misinformation | | | |
| LLM10 | Unbounded Consumption | | | |

## OWASP Top 10 for Agentic Applications (2026)

| ID | Risk | Applies? | Our threats | Controls |
|---|---|---|---|---|
| ASI01 | Agent Goal Hijack | | | |
| ASI02 | Tool Misuse and Exploitation | | | |
| ASI03 | Identity and Privilege Abuse | | | |
| ASI04 | Agentic Supply Chain Vulnerabilities | | | |
| ASI05 | Unexpected Code Execution (RCE) | | | |
| ASI06 | Memory and Context Poisoning | | | |
| ASI07 | Insecure Inter-Agent Communication | | | |
| ASI08 | Cascading Failures | | | |
| ASI09 | Human-Agent Trust Exploitation | | | |
| ASI10 | Rogue Agents | | | |

## Accepted risks

| Threat | Why accepted | Accepted by | Review date |
|---|---|---|---|
