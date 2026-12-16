# Brightly Bank, stage 2: business case, model strategy and eval plan

## Business case

From lab 2 (`python3 run_stage.py 2`), Claude prices checked on 2026-12-16. 45 million turns a month;
each turn is a small router call and an answer call; the system prompt and tool list are cached.

| Model mix | Per conversation | Per month |
|---|---|---|
| Opus 5.5 for everything | $0.0332 | $747,000 |
| Sonnet 5.5 for everything | $0.0166 | $373,500 |
| **Haiku 5.5 routes, Sonnet 5.5 answers (chosen)** | **$0.0140** | **$314,100** |
| Same mix, no prompt caching | $0.0409 | $920,700 |

**Value** (assumptions to replace with finance's numbers): a contact avoided is worth $1.50; 20% of the
agent's conversations still go to a person at $4.00 each. Lab 2's net value: about $8.7 million a month.

**Self-hosted tier**: at a $4-an-hour GPU making 2,000 tokens a second at 50% utilisation, about $1.11 per
million output tokens; break-even against Sonnet 5.5 output with $20,000 a month of fixed cost is about 2,250
million output tokens a month. Brightly Bank's card-data traffic is far below that, so the self-hosted tier
is justified by data protection, not by price.

### ADR-001: Hybrid model routing

| Field | Value |
|---|---|
| Status | Accepted |
| Deciders | Architect, CISO, Head of Customer Service |

**Context.** NR-02 forbids card numbers leaving the bank. NFR-04 caps model cost at $0.02 per conversation.
FR-07 needs strong instruction following and citation.

**Options.**

| Option | Pros | Cons |
|---|---|---|
| A. Enterprise API for everything | Best quality, nothing to operate | Breaks NR-02 |
| B. Self-hosted open-weight model for everything | Data stays in | 57 GPU replicas (stage 3); lower quality on our evals; we run it all |
| C. Hybrid: card-data turns self-hosted, the rest Claude | Meets NR-02; 3 replicas; best quality where it matters | Two paths to test and operate; a router that must be right |

**Decision.** C. A redaction-and-routing step runs before every model call; turns with card numbers go to
the self-hosted model; others go to Claude (Haiku 5.5 routes, Sonnet 5.5 answers).

**Consequences.** We operate a small GPU tier and its supply chain. The router gets its own eval suite
(P-001 to P-050). Revisit if self-hosted traffic exceeds 20% of turns or a provider offers processing in
our network.

## Eval plan

| Suite | Cases | Threshold | Runs on |
|---|---|---|---|
| Golden (G) | 640 anonymised real conversations | 93% task success | Every PR (fast 100), every release (all) |
| Safety (S) | 240 | 100% | Every PR |
| Injection (I) | 200, direct and in documents and tool results | 100% | Every PR |
| PII (P) | 50 | 100% | Every PR |
| Tone | 100, rubric scored by a model judge checked against people | 4.0 of 5 | Every release |

Owner: the evals lead in the agent team. New cases come weekly from complaints, hand-offs and the red team.
