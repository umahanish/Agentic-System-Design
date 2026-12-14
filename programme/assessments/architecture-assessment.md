# Agentic System Design: post-course assessment

**Time:** 40 minutes, closed book. **Pass mark:** 70% (14 of 20).
Written for this course; not taken from any exam. Questions 1 to 15 are multiple choice (one best
answer); 16 to 20 are short answers scored 0 or 1 with the answer key.

1. A process has fixed steps: extract fields, validate, file. Which pattern fits?
   a) Multi-agent  b) Workflow (chain) controlled by your code  c) Autonomous agent  d) Fine-tuned model
2. "Rebook me on the next flight that gets me home tonight" fits which pattern best?
   a) Single call  b) Workflow  c) Agent inside guardrails  d) Batch job
3. When does a multi-agent design earn its extra cost?
   a) Always; more agents are more accurate
   b) When sub-tasks need different tools, context or permissions
   c) When latency must be as low as possible
   d) Never in production
4. In banking, who should execute a money movement?
   a) The model, once it is confident
   b) Deterministic code, after the model proposes and policy and approval checks pass
   c) The customer's browser
   d) The fallback provider
5. What does an agent's step budget protect against?
   a) Slow disks  b) Infinite loops, cost attacks and stuck tools  c) Expired certificates  d) Model drift
6. What is the main job of the semantic cache?
   a) Store user passwords
   b) Answer repeated, equivalent questions without a model call, cutting cost and latency
   c) Keep conversation history
   d) Replace the vector database
7. Why add change data capture (CDC) to a RAG system?
   a) To encrypt documents
   b) To keep the index fresh when source records change
   c) To reduce prompt size
   d) To log model outputs
8. Which gate in the prototype-to-production journey asks "Is it safe?"
   a) Gate 1  b) Gate 2  c) Gate 3  d) There is no such gate
9. An e-commerce agent reads product reviews written by the public. The main new risk is:
   a) Indirect prompt injection  b) GPU memory  c) DNS failure  d) Token limits
10. In a human-in-the-loop policy matrix, what decides whether an action needs approval?
    a) The time of day
    b) The action's risk and reversibility, set by policy for each tool
    c) The model's confidence score alone
    d) The user's seniority
11. 1,000,000 requests a day with a peak factor of 6. Roughly what is the peak RPS?
    a) 12  b) 69  c) 600  d) 6,000
12. Peak 69 RPS and p95 latency 8 seconds. By Little's law, roughly how many concurrent sessions?
    a) 9  b) 77  c) 556  d) 5,520
13. Two systems handle the same daily volume, but one has a much higher peak factor and longer latency budget. Which needs more pods?
    a) Neither; the daily total decides fleet size
    b) The one with the higher peak factor and longer latency
    c) The one with the lower peak
    d) It depends only on the model
14. Why does the reference architecture put a model gateway with a fallback provider in front of the model?
    a) To hide the API key from developers only
    b) To survive a provider outage or rate limit and to route by cost and capability
    c) To fine-tune the model
    d) To store embeddings
15. What should an output guardrail check before a reply reaches the user?
    a) Network latency
    b) Policy violations, leaked personal data and unsupported claims
    c) Disk usage
    d) Pod count
16. Name the three gates on the path from prototype to scale, as the course words them.
17. Give two reasons the healthcare scenario keeps safety-critical paths deterministic and clinicians in charge.
18. List four layers a request passes through between the API gateway and the response.
19. Your agent platform must grow from 1M to 5M requests a day. Name three things, besides pods, that must change.
20. Describe how you would show a sponsor that a new guardrail works and does not block good requests.
