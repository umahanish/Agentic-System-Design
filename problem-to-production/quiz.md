# Quiz

Thirty-two questions, four per stage. Answers are folded under each question. Use them as a check at the
end of each stage, or all together as the final assessment (pass mark: 24 of 32).

## Stage 1: Problem and requirements

**1.** What did the tribunal decide in *Moffatt v. Air Canada* (2024), and what is the lesson for an agent team?
<details><summary>Answer</summary>The airline is responsible for what its website chatbot says; the chatbot is not a separate entity. What your agent says, your company has said, so policy answers must come from the current policy source and be tested.</details>

**2.** Rewrite "The agent shall respond quickly" as a testable EARS requirement.
<details><summary>Answer</summary>For example: "When a signed-in customer sends a message, the agent shall show the first token within 1.5 s at the 95th percentile." It has a trigger, "shall", a number and a unit.</details>

**3.** Which EARS pattern starts with "If ... then ...", and why does it matter most for agents?
<details><summary>Answer</summary>Unwanted behaviour. Agents fail in ways normal software doesn't (hijacked goals, provider outages, wrong tools), and these requirements force you to say what happens then.</details>

**4.** A contact type is a fixed five-step procedure. Should it get an agent?
<details><summary>Answer</summary>Probably not: a form or a workflow is cheaper, faster and more predictable. Choose the lowest rung of the ladder that meets the bar; the agent can start the workflow.</details>

## Stage 2: Planning

**5.** Why do output tokens matter more than input tokens in a cost model?
<details><summary>Answer</summary>They cost several times more per token (for Claude Sonnet 5.5, $10 against $2 per million on 2026-12-16), and they also add latency one token at a time.</details>

**6.** In lab 2, what took Brightly Bank's mixed setup from $920,700 to $314,100 a month?
<details><summary>Answer</summary>Prompt caching of the stable prefix (system prompt and tools), which is read at about a tenth of the input price.</details>

**7.** When does a self-hosted open-weight model pay for itself on price alone?
<details><summary>Answer</summary>Above the break-even volume, where the fixed costs (GPUs, people, on-call, idle capacity) are lower than the API's per-token cost for the same tokens. Below it, the API is cheaper; banks often self-host for data protection rather than price.</details>

**8.** Why write the eval plan before any code?
<details><summary>Answer</summary>Evals are the tests of an agent. Without them you can't tell whether a change helped, and you can't gate a release.</details>

## Stage 3: Design

**9.** Use Little's law: 50 turns a second, 4 seconds each. How many turns are in flight?
<details><summary>Answer</summary>200.</details>

**10.** Why does the tool gateway, and not the model, decide whether a transfer is allowed?
<details><summary>Answer</summary>The model can be persuaded by anything it reads (goal hijack). The gateway decides from the verified identity, the scopes and the limits, which no prompt can change.</details>

**11.** Which OWASP Agentic risk does the $1 car chatbot show, and which control would have stopped the commitment?
<details><summary>Answer</summary>ASI01 Agent Goal Hijack (with LLM01 Prompt Injection). Prices and offers come only from tools; the agent can't make a commitment no tool returned.</details>

**12.** In lab 3, why did routing only card-data turns to the self-hosted model cut replicas from 57 to 3?
<details><summary>Answer</summary>Only about 5% of turns hold card numbers, so the self-hosted tier serves 5% of the load. The routing decision is also a capacity decision.</details>

## Stage 4: Sandbox

**13.** Why did the vLLM CPU server fail at start in our sandbox, and what fixed it?
<details><summary>Answer</summary>It reserved more memory for the KV cache than the sandbox had. Setting VLLM_CPU_KVCACHE_SPACE=1 (GiB) fixed it. On GPUs the equivalent levers are --gpu-memory-utilization and --max-model-len.</details>

**14.** Name three problems with downloading model weights when a pod starts.
<details><summary>Answer</summary>Slow and unreliable starts; a dependency on a public hub in production; a supply-chain risk because the bytes may differ from those you tested.</details>

**15.** What four things does the smoke test check?
<details><summary>Answer</summary>Health, the served model name, a chat completion with tokens and a finish reason, and that the token metric moved.</details>

**16.** Why does the sandbox use a tiny model with random weights?
<details><summary>Answer</summary>It exercises the real serving stack (vLLM, tokenizer, KV cache, metrics) on a CPU with no download or licence question. Its answers mean nothing; its plumbing is real.</details>

## Stage 5: Development

**17.** How did the EchoLeak instructions reach Microsoft 365 Copilot's model without the attacker talking to it?
<details><summary>Answer</summary>Through an email in the user's mailbox. Copilot's retrieval pulled it into the model's context when the user asked an ordinary question.</details>

**18.** Why does the gateway take the user's identity from the token and not from the tool arguments?
<details><summary>Answer</summary>The model writes the arguments, and the model can be tricked. The token is signed by the identity provider.</details>

**19.** Which errors do you retry, and how?
<details><summary>Answer</summary>429 and 5xx, with exponential backoff and jitter, a cap and a timeout. Not a 4xx your request caused: it will fail the same way every time.</details>

**20.** Why does the card-number detector use the Luhn check?
<details><summary>Answer</summary>To avoid flagging every long number (account numbers, references) as a card, which would send too much traffic to the self-hosted model and annoy customers.</details>

## Stage 6: Preprod

**21.** What is goodput?
<details><summary>Answer</summary>The rate of requests that met the SLO. Throughput can rise while goodput falls, when the extra requests are too slow.</details>

**22.** What is the knee in a step load test, and what causes it in a model server?
<details><summary>Answer</summary>The point where more users add latency faster than throughput. The server's batch is full and new requests queue.</details>

**23.** Why plan capacity from the last step inside the SLO?
<details><summary>Answer</summary>Above it customers get a broken latency promise. The most a server survived is not the most it can serve well.</details>

**24.** DPD's chatbot started swearing after a system update. Which practice would have caught it?
<details><summary>Answer</summary>Running the full eval and red-team suites, including tone and brand cases, on every change to the model, prompt or platform before release.</details>

## Stage 7: Production readiness

**25.** A 99.9% SLO over 45 million turns a month: what is the error budget?
<details><summary>Answer</summary>45,000 bad turns.</details>

**26.** Why do burn-rate alerts use a long and a short window?
<details><summary>Answer</summary>The long window shows the problem is real and big enough; the short window shows it is still happening, so nobody is woken for a problem that has stopped.</details>

**27.** Name three controls that would have prevented the Replit database deletion.
<details><summary>Answer</summary>Separate development and production environments; least privilege (no delete rights for the agent); human approval for irreversible actions. Tested backups and rollback limit the damage.</details>

**28.** One readiness item is open and marked as a blocker a week before launch. What is the decision?
<details><summary>Answer</summary>NO-GO until it has evidence. One open blocker means no-go.</details>

## Stage 8: Go-live

**29.** Why does the canary wait at 1% instead of promoting?
<details><summary>Answer</summary>Too few requests to trust latency and cost numbers. Errors and quality drops still roll back at once.</details>

**30.** What must share one version number in an agent release?
<details><summary>Answer</summary>Images by digest, prompts and tool descriptions, model ID or revision, tool scopes and policy, configuration and flags (and the eval suite version it passed).</details>

**31.** Why is a shadow test of a transfer tool dangerous?
<details><summary>Answer</summary>The shadow agent would also call the tool and move money twice. Shadow only read-only paths, or stub the actions.</details>

**32.** Knight Capital lost more than $460 million in 45 minutes after a bad deployment. Which two controls from stage 8 limit that kind of damage most?
<details><summary>Answer</summary>Releasing in small steps with automatic gates, and a fast, rehearsed rollback or kill switch. Removing dead code and flags prevents the trigger.</details>
