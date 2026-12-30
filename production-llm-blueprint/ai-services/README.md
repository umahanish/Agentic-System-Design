# Cloud AI services: managed or cloud-native?

[Back to the blueprint](../README.md) · per cloud: [AWS](aws.md) · [Azure](azure.md) · [Google Cloud](gcp.md) ·
[catalog](catalog.md) · [lab 9](../labs/README.md#lab-9-managed-or-cloud-native)

An enterprise that plans to use AI on AWS, Azure or Google Cloud meets the same question for every
building block: **use the cloud's managed AI service, or build it from cloud-native, open-source parts
that you run yourself?** This guide answers it for each block, on each cloud, with the reasons, the money
and the Brightly Bank assistant as the worked example. It is a companion to the blueprint:
[step 01](../blueprint/01-decide-what-you-build.md) decides how the *model* is supplied, and this guide
applies the same thinking to everything around it: agents, memory, retrieval, search, guardrails,
evaluation, training, documents, speech and tracing.

![From fully managed to cloud-native](../assets/ai-services-spectrum.svg)

| | |
|---|---|
| **Level** | Intermediate to advanced. No code is needed to use the guide; lab 9 is Python |
| **Audience** | Architects, platform and ML engineers, and the people who approve their designs |
| **Prerequisites** | Blueprint [step 01](../blueprint/01-decide-what-you-build.md) and the [cloud map](../cloud-map.md) |
| **Time** | One session of about 3 hours: the guide (90 minutes), lab 9 (45 minutes), the ADR exercise (45 minutes) |
| **Runs on** | Lab 9 and every check run offline with Python 3.10 or newer: no cloud account and no cost |

> [!IMPORTANT]
> Everything here was checked on **21 December 2026** against each vendor's own pages ([sources](#sources)).
> AI services are renamed, moved from preview to general availability, and retired faster than any other
> part of the cloud. Google renamed Vertex AI to Gemini Enterprise Agent Platform in April 2026, and then to
> the **Gemini platform** later that year (its name-changes page was last updated 23 December 2026), and
> Microsoft renamed Azure AI Foundry to **Microsoft Foundry** and Azure AI services to **Foundry Tools** in
> November 2025. Check the name, the status (preview or GA) and the region again before you decide.

## Two meanings of "cloud-native": agree on one first

The same words mean opposite things in different meetings, and a design review can go wrong on that alone.

| When someone says | They usually mean | In this guide it is called |
|---|---|---|
| "Use the **cloud-native** AI services" | The cloud's own services: Bedrock, Microsoft Foundry, the Gemini platform | **Managed** |
| "Build it **cloud-native**" (the CNCF sense) | Containers, Kubernetes and open-source parts that run on any cloud: vLLM, KServe, Qdrant, OpenTelemetry | **Cloud-native** |
| "A **managed service**" from a third party | Anthropic's own API, Databricks, a hosted vector database | **Managed** too, with a second vendor, contract and data path |

So in this guide: **managed** means someone else runs it and you call it; **cloud-native** means you run
open-source parts on managed Kubernetes (EKS, AKS or GKE), so the same design moves between clouds. Write
the meaning you use at the top of your ADR.

## Six tiers, from fully managed to self-run

Most enterprises use several tiers at once. The choice is made **per component**, not once per company.

| Tier | You run | The provider runs | AWS | Azure | Google Cloud | Pick it when |
|---|---|---|---|---|---|---|
| **1. SaaS assistant** | Settings, data connections | Everything else | Amazon Quick Suite | Microsoft 365 Copilot, Copilot Studio | Gemini Enterprise | Staff need an assistant over company data, and nothing is customer-facing |
| **2. Prebuilt AI APIs** | The calls and the data you send | The models and the scaling | Textract, Transcribe, Translate | Foundry Tools: Document Intelligence, Speech, Translator | Document AI, Speech-to-Text, Translation | A common task (read a form, transcribe a call) that a ready model does well |
| **3. Models and agents as a service** | Prompts, tools, agent code, evals | GPUs, model serving, and optionally the agent runtime, memory and gateway | Amazon Bedrock, Bedrock AgentCore | Foundry Models, Foundry Agent Service | Model garden, Agent runtime | The default for generative AI. The only way to use Claude, whose weights are not released |
| **4. Managed ML platform** | Your weights, training code, data | Training jobs, endpoints, registries | SageMaker AI | Azure Machine Learning | Gemini platform managed training and online inference | You must run weights you trained or chose, without a team that runs GPUs |
| **5. Cloud-native** | vLLM, KServe, Qdrant, Argo, OpenTelemetry, upgrades, on-call | The Kubernetes control plane and the VMs | EKS | AKS | GKE | Residency, portability, steady high volume, or control the managed service does not give |
| **6. Your own VMs or data centre** | Everything, down to drivers | Power and building (or nothing) | EC2 GPU instances | GPU VMs | GPU VMs | Rules forbid the tiers above, or use is very high and steady all year |

Going down a tier gives you more **control** and **portability**, and gives you more to **run**:
patching, scaling, GPU drivers, model upgrades, security fixes and the pager. Going up a tier gives you
**speed** and **less work**, and ties you more to one vendor's names, limits and price list.

The [catalog](catalog.md) lists the managed service on each cloud for 17 capabilities, with the
cloud-native part that does the same job beside it.

## When to use managed services

Use a managed service by default. It is the right answer unless a fact below says otherwise.

- **You want the best models.** Claude and the other frontier models are only offered as managed services;
  their weights are not released. Self-hosting means a different, usually weaker, model.
- **Volume is low, spiky or unknown.** Per-token billing costs nothing when nobody uses it; a GPU costs the
  same every hour it is on.
- **You have no team that runs GPUs.** A self-hosted model needs people for drivers, upgrades, autoscaling,
  security fixes and incidents, at night too. Those people are usually the largest cost.
- **Time to market matters.** Knowledge bases, guardrails, agent memory and evaluation take days on a
  managed service and weeks to build and harden yourself.
- **You need the provider's certifications and SLA.** The provider's compliance reports and uptime terms
  cover the service; for your own stack you produce the evidence.

## When to go cloud-native

Go cloud-native for a component when you can name one of these facts. "No lock-in" on its own is
usually not enough: two stacks double the work ([cloud guide](../../problem-to-production/visual-journey/cloud-guide.md)).

- **Residency.** The data must be processed in a country or network where the managed service does not
  process it. Check the deployment type, not only the region (see [below](#2-is-the-model-offered-there)).
- **Your own weights.** A fine-tuned adapter or a chosen open-weight model must run somewhere; at steady
  volume, with a GPU team, that is your cluster (tier 5); without one, a managed ML platform (tier 4).
- **Cost at steady, high volume, between options that pass the same evals.** Self-hosting can be far
  cheaper per turn at high volume ([lab 9](#the-money-per-token-against-gpu-hours)), but only a model
  that passes your golden, safety and PII suites is an option at all.
- **A model you can keep.** Managed models are retired on the provider's schedule. Open weights in a
  signed image stay as they are until you change them.
- **Portability required by a regulator or by contract.** Some regulators ask for an exit plan and a test
  of it. Open interfaces (OpenAI-compatible APIs, MCP, OpenTelemetry, SQL with pgvector) make it real.
- **Control the service does not give.** Custom decoding or batching, a network with no internet path,
  latency targets that need the model next to the agent.

Most real systems are **hybrid**: managed for most components, cloud-native for the one or two that a
fact forces. Brightly Bank is exactly that.

## The decision, in order

![The questions, in order](../assets/ai-services-decision.svg)

Ask the questions in this order for each component. Hard facts remove options before money is discussed;
money decides only between options that are still on the table. Lab 9's `choose` function applies the
same order.

### 1. Where must the data be processed?

A legal fact, from your regulator, contract or privacy team. Write it per data class: Brightly Bank's card
data must stay in Qatar; its other turns may leave the country after redaction.

### 2. Is the model offered there?

Check three things, with the date: the **model** (not every model is in every region), the **region**, and
the **deployment type**, which decides where a request is processed:

| Cloud | Processing location is set by | Options |
|---|---|---|
| AWS | Bedrock inference profile | In-region, geographic cross-region (for example US or EU), global cross-region |
| Azure | Foundry Models deployment type | Global, Data Zone (US, EU or APAC) or Standard and Regional (one geography), for standard, provisioned and batch deployments |
| Google Cloud | Endpoint location | A regional endpoint, or the global endpoint |

A global deployment usually has the most capacity and the newest models, and the weakest residency
promise. For regulated data, read the provider's terms for that deployment type, not the marketing page.

### 3. Must you run your own weights?

Yes for a fine-tuned open-weight model or adapter you must serve, or a model chosen for licence or
residency reasons. Then the question is only *who runs the GPUs*: a managed ML platform (tier 4) or your
cluster (tier 5). Managed fine-tuning of a provider's model (tier 3) is a third option when the provider
offers it for the model you need.

### 4. Does the cheaper option pass the eval gate?

Run the same golden, safety and PII suites ([step 12](../blueprint/12-testing-the-llm.md)) on every option.
An option that fails is not cheaper; it is wrong. Brightly's open-weight model is far cheaper and fails
the full golden suite ([ADR-001](../../problem-to-production/worked-example/02-business-case.md)), so it
answers only the turns that residency forces onto it.

### 5. What does each option cost a month?

Per-token bills against GPU hours, the platform around them and the people who run it. See
[the money](#the-money-per-token-against-gpu-hours).

### 6. Who runs it at 3 a.m.?

Cloud-native needs a named team for GPUs, upgrades, scaling and incidents. No team means managed (tier 3
or 4), whatever the spreadsheet says.

### 7. Write it down

One ADR line per component: the tier, the reason, the fact that would change the decision, and the way
out. Use the [ADR template](../../problem-to-production/templates/adr.md) and review it when prices,
models or rules change.

## The money: per-token against GPU-hours

![Where the monthly bills cross](../assets/ai-services-break-even.svg)

The two ways of paying behave differently. A managed model is billed **per token**: the bill grows in a
straight line with use and is zero when nobody uses it. A self-hosted model is billed **per GPU-hour**,
plus the platform and the people: the bill is almost flat, then steps up when you add replicas. At low
volume managed wins easily; at Brightly's volume (about 51 million redacted turns a month) the self-hosted
bill is far lower. That is why cost is question 5, not question 1: the cheaper model fails the evals.

| How you pay | AWS | Azure | Google Cloud | Use it for |
|---|---|---|---|---|
| **Per token, on demand** | Bedrock on-demand (Standard tier) | Global, Data Zone or Standard deployments | Standard PayGo | Unknown, spiky or growing use |
| **Faster or cheaper per token** | Priority (premium) and Flex (discount) tiers | | Priority PayGo and Flex PayGo | Latency-critical turns (priority); work that can wait (flex) |
| **Batch** | Batch inference, about half the on-demand price for supported models | Global and Data Zone Batch | Batch inference | Offline jobs: summaries, classification, evaluation runs |
| **Reserved model capacity** | Provisioned Throughput (model units by the hour, optional 1- or 6-month term) | Provisioned deployments (PTUs) | Provisioned Throughput | A steady base load with a latency SLO; burst to on-demand |
| **GPU-hours (self-hosted)** | EC2 on-demand, Spot, Savings Plans | VMs on demand, Spot, reservations | VMs on demand, Spot, committed use discounts | Tier 4 and 5; reserve only the base load you have measured |

Prices change monthly, so this guide quotes none as fact; lab 9 uses illustrative numbers that you
replace. Four levers move the managed bill more than any discount:

1. **Prompt caching.** The system prompt, tool definitions and long context repeat on every turn; cached
   input tokens cost a fraction of fresh ones. In lab 9, caching 70% of input halves Brightly's bill.
2. **Routing.** Send simple turns to a small, cheap model and hard ones to a large model (ADR-001: Haiku
   routes, Sonnet answers).
3. **Batch.** Anything nobody waits for goes to batch.
4. **Shorter prompts and answers.** Retrieval that sends three good passages, not twenty.

And three costs that are easy to forget on the self-hosted side: **idle GPUs** (lab 1: a GPU pool that
does not scale to zero), **people** (usually larger than the GPUs), and **GPU quota** that a region lists
but cannot give you ([step 14](../blueprint/14-scaling-to-1m-users.md)).

## Brightly Bank: one decision per component

The same assistant, decided component by component. The [lab 9](../labs/README.md#lab-9-managed-or-cloud-native)
demo prints the first six rows from `choose`; the rest follow the same rules.

| Component | Tier | AWS | Azure | Google Cloud | Reason | Revisit when |
|---|---|---|---|---|---|---|
| **Answers for redacted turns (95%)** | Managed model | Claude in Bedrock | Claude in Microsoft Foundry | Claude in the Gemini platform | Default: the only option that passes the golden suite | A cheaper option passes the same suites |
| **Answers for card-data turns (5%)** | Cloud-native | Not in Qatar: the bank's data centre | vLLM on AKS, Qatar Central | vLLM on GKE, Doha | Residency: card data stays in Qatar | A provider processes Claude in-country |
| **Card-dispute adapter (LoRA)** | Cloud-native | vLLM serves it | vLLM serves it | vLLM serves it | Own weights, and the GPU team already exists | |
| **Prompt guardrail** | Managed | Bedrock Guardrails | Prompt Shields | Model Armor | Default, on redacted text; card-data turns are screened in-country by the cluster's own checks | The managed guardrail is offered in-country |
| **Knowledge search (RAG)** | Managed database, open interface | pgvector on Aurora or RDS | pgvector on Azure Database for PostgreSQL | pgvector on Cloud SQL or AlloyDB | Lab 9's scoring matrix: managed to run, easy to leave | Search quality needs hybrid ranking the database cannot give |
| **Reading uploaded statements** | Prebuilt AI API | Textract | Document Intelligence | Document AI | Default, in the in-country region only, because statements carry account data | The service is not offered in-country: open-source OCR in the cluster |
| **Agent runtime** | Cloud-native | EKS | AKS | GKE | Already built in steps 05 to 09, with mTLS, policies and signed images in the cluster | A new team without Kubernetes skills: a managed agent runtime |
| **Evaluation gate** | Cloud-native | `evals/` in the pipeline | `evals/` in the pipeline | `evals/` in the pipeline | The same gate must judge every option on every cloud | |
| **Tracing** | Hybrid | OpenTelemetry to CloudWatch | OpenTelemetry to Azure Monitor | OpenTelemetry to Cloud Trace | Open format, managed back end: the back end can change without touching the code | |

Notice the pattern: the bank's own **interfaces** are open (OpenAI-compatible model API, MCP for tools,
SQL for retrieval, OpenTelemetry for traces), and **behind** each interface it uses whatever is managed and
allowed. That keeps the exit plan real without running everything itself.

## Enterprise rules that hold on every cloud

- **One AI gateway in front of every model.** One place for identity, quotas and cost per team, logging,
  model routing and fallback: API Management's AI gateway, Agent Gateway on Google Cloud, Bedrock Gateway
  (gated preview at re:Invent 2026), or a cloud-native one such as Envoy AI Gateway in the cluster.
- **Workload identity and private endpoints, never API keys.** Reach managed AI services over PrivateLink,
  Private Endpoint or Private Service Connect, with the pod's own identity ([step 07](../blueprint/07-identity.md)).
- **Read the data-processing terms of each service.** Whether prompts are stored, for how long, where, who
  may review them for abuse monitoring and whether you can switch that off. These differ by service and by
  deployment type.
- **Treat preview as preview.** Many agent features were in preview in December 2026. Preview terms
  usually exclude the SLA and some compliance scope: use them in production only with a written risk
  acceptance.
- **Plan for model retirement.** Pin model versions, watch the provider's deprecation notices, and keep
  the eval gate ready to test the replacement before the retirement date.
- **Allow-list AI services per environment.** Service control policies (AWS), Azure Policy and Organization
  Policy (Google Cloud) decide which AI services and regions each account, subscription or project may use.
- **Ask for quota early.** Tokens a minute, provisioned capacity and GPUs are limited per region and per
  model ([step 14](../blueprint/14-scaling-to-1m-users.md)).
- **One cloud unless a fact names two.** Choose the cloud with the [cloud guide](../../problem-to-production/visual-journey/cloud-guide.md);
  use its managed services by default inside it.

## Common mistakes

- **Deciding once for the whole company.** "We are a managed-services company" or "we build everything on
  Kubernetes" both lose: decide per component, from facts.
- **Comparing costs of options that do not pass the same evals.** A cheaper model that gives wrong answers
  is not cheaper.
- **Forgetting the people.** A self-hosted model's bill is GPUs plus platform plus on-call engineers.
- **Reading the region, not the deployment type.** A model "in your region" may still process requests
  elsewhere on a global deployment.
- **Building what the managed service already does well, to avoid lock-in.** Keep the interface open
  instead and use the managed service behind it.
- **Using preview services for regulated data without saying so.**

## Best-practice checklist

- [ ] The meaning of "managed" and "cloud-native" is written at the top of the ADR
- [ ] Every component has a tier, a reason, a "revisit when" and a way out
- [ ] Residency is answered per data class, with the deployment type and region checked and dated
- [ ] Cost is compared only between options that pass the same eval suites
- [ ] The self-hosted cost includes platform and people, and the GPU quota is confirmed in writing
- [ ] Every managed model call goes through one AI gateway with workload identity and a private endpoint
- [ ] Preview services in production have a written risk acceptance
- [ ] Model versions are pinned, and retirement dates are on someone's calendar

## The pages in this guide

| Page | What it holds |
|---|---|
| [AWS](aws.md) | Each AWS AI service: what it does, when to use it, when to go cloud-native instead |
| [Azure](azure.md) | The same for Microsoft Foundry, Foundry Tools, Azure AI Search, Azure ML and AKS |
| [Google Cloud](gcp.md) | The same for the Gemini platform (formerly Vertex AI), GKE and the AI APIs |
| [Catalog](catalog.md) | One table: 17 capabilities, three clouds, and the cloud-native option |
| [Lab 9](../labs/README.md#lab-9-managed-or-cloud-native) | Price a component both ways, find the break-even, and code the decision rules |
| [Quiz](../quiz.md) | Questions 31 to 36 test this guide |

## Exercise: your own ADR (45 minutes)

Pick a use case from this repository ([banking](../../02-banking/), [airline](../../03-airline/),
[healthcare](../../01-healthcare/), [e-commerce](../../04-ecommerce/) or [insurance](../../05-insurance/))
and one cloud. List six components, decide each with the seven questions, and write one ADR line per
component. Then change one fact (a new regulator rule, ten times the volume, the GPU team leaves) and say
which lines change.

## Sources

Checked on 21 December 2026; the full list with what each source confirms is in the module's
[sources page](../sources.md#ai-services-guide).
