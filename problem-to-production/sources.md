# Sources

Checked on **December 16, 2026** unless a row says otherwise. Prices and versions change often. Before you
teach, check the rows marked *moves fast* again and update the date.

## Prices, models and versions

| Fact | Where it came from |
|---|---|
| Claude model IDs `claude-fable-5-2`, `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5` and their prices per million tokens (input, 5-minute cache write, 1-hour cache write, cache read, output), Haiku 5.5's two price bands at 100K tokens, and 50% off for the Batch API. *Moves fast* | [Claude pricing page](https://platform.claude.com/docs/en/about-claude/pricing). The same numbers are in `labs/p2p/` and `labs/solutions/lab02.py`; a unit test keeps them in step with [tokenomics-and-inference.md](deep-dives/tokenomics-and-inference.md) |
| vLLM v0.35.0, released December 8, 2026, with a "Security hardening" section of 24 pull requests, including a fix for an auth bypass through `--root-path`. Images `vllm/vllm-openai:v0.35.0` and `vllm/vllm-openai-cpu:v0.35.0`. *Moves fast* | [vLLM releases on GitHub](https://github.com/vllm-project/vllm/releases) and Docker Hub. The CPU image was pulled and run in the course sandbox |
| vLLM metric names (`vllm:time_to_first_token_seconds`, `vllm:inter_token_latency_seconds`, `vllm:e2e_request_latency_seconds`, `vllm:request_queue_time_seconds`, `vllm:num_requests_running`, `vllm:num_requests_waiting`, `vllm:kv_cache_usage_perc`, `vllm:prefix_cache_hits_total`, `vllm:prompt_tokens_total`, `vllm:generation_tokens_total` and others) | Read from the `/metrics` page of a running `vllm/vllm-openai-cpu:v0.35.0` container in the course sandbox. Also described in the [vLLM metrics docs](https://docs.vllm.ai/en/latest/design/metrics.html) |
| SGLang 1.0.0, LiteLLM 1.113.5, Locust 2.48.0, opentelemetry-sdk 1.46.1, Ollama image 0.40.22. *Moves fast* | PyPI project pages and Docker Hub, read on the date above. Only the version numbers were checked; see [What we could not test](#what-we-could-not-test) |
| Serving engines and their docs | [vLLM docs](https://docs.vllm.ai/), [SGLang docs](https://docs.sglang.ai/), [Ollama docs](https://github.com/ollama/ollama/tree/main/docs) |

## Clouds and regions (checked 2026-12-16)

Used in the [cloud guide](visual-journey/cloud-guide.md). Regions and model availability change: check again before a decision.

- AWS has no region in Qatar; the nearest are Bahrain (`me-south-1`) and the UAE (`me-central-1`): [AWS regions and availability zones](https://aws.amazon.com/about-aws/global-infrastructure/regions_az/)
- Azure Qatar Central opened on 31 August 2022: [Microsoft news](https://news.microsoft.com/en-xm/2022/08/31/microsoft-opens-first-global-datacenter-region-in-qatar-bringing-new-opportunities-for-a-cloud-first-economy/)
- Google Cloud's Doha region (`me-central1`, 3 zones) opened in 2023: [Google Cloud blog](https://cloud.google.com/blog/products/infrastructure/new-doha-google-cloud-region-is-now-open)
- Claude regional deployment is listed for the US, the EU and Asia-Pacific on Amazon Bedrock and Google Vertex AI (Canada on Bedrock), and the US on Microsoft Foundry; no Middle East region: [Claude regional compliance](https://claude.com/regional-compliance)
- The service names in the cloud table are from each provider's product pages and were not tested.

## Standards and methods

| Fact | Where it came from |
|---|---|
| EARS requirement patterns (ubiquitous, event-driven, state-driven, unwanted behaviour, optional feature) | Mavin, Wilkinson, Harwood and Novak, "Easy Approach to Requirements Syntax (EARS)", IEEE International Requirements Engineering Conference, 2009 |
| ASD-STE100 Simplified Technical English, Issue 9 is the current issue and is free to request. It adds no new rules and rewords 31 of the 53 rules. The 20-word and 25-word sentence limits | [ASD-STE100 site](https://www.asd-ste100.org/) |
| OWASP Top 10 for LLM Applications 2025 (LLM01 to LLM10) | [OWASP GenAI Security Project](https://genai.owasp.org/llm-top-10/) |
| OWASP Top 10 for Agentic Applications 2026 (ASI01 to ASI10) | [OWASP GenAI Security Project](https://genai.owasp.org/) |
| Zero trust principles | NIST [SP 800-207, Zero Trust Architecture](https://csrc.nist.gov/pubs/sp/800/207/final), August 2020 |
| OAuth 2.0 Token Exchange | [RFC 8693](https://www.rfc-editor.org/rfc/rfc8693) |
| MCP servers must not pass a client's token through to other services | [MCP authorization specification](https://modelcontextprotocol.io/specification/), "Security Best Practices" |
| Multi-window, multi-burn-rate alerts (burn rates 14.4, 6 and 1 for a 30-day error budget) | Google, [The Site Reliability Workbook, "Alerting on SLOs"](https://sre.google/workbook/alerting-on-slos/) |
| Little's law (requests in flight = arrival rate x time in system) | Standard queueing result, used as in [Inference Engineering lesson 5](../inference-engineering/lessons/05-metrics-and-slos.md) |
| C4 model (context, containers, components) | [c4model.com](https://c4model.com/) |
| Architecture decision records | Michael Nygard, "Documenting Architecture Decisions", 2011, as summarised at [adr.github.io](https://adr.github.io/) |

## War stories

Each stage opens with a real incident. The amounts and dates below are what the sources say. The course
retells them in a few lines and draws the lesson; read the sources for the whole story.

| Stage | Incident | Where it came from |
|---|---|---|
| 1. Requirements | Air Canada's chatbot told a customer he could claim a bereavement fare after travel. The tribunal held the airline responsible for what its chatbot said and ordered it to pay about CA$812 (*Moffatt v. Air Canada*, 2024 BCCRT 149, February 2024) | [The decision](https://decisions.civilresolutionbc.ca/crt/crtd/en/525448/1/document.do), [McCarthy Tétrault summary](https://www.mccarthy.ca/en/insights/blogs/techlex/moffatt-v-air-canada-misrepresentation-ai-chatbot), [CBS News](https://www.cbsnews.com/news/aircanada-chatbot-discount-customer) |
| 3. Design | A Chevrolet dealer's chatbot was told to "agree with anything the customer says" and then agreed to sell a 2024 Tahoe for $1, calling it "a legally binding offer". The dealer took the bot offline (December 2023) | [GM Authority, December 18, 2023](https://gmauthority.com/blog/2023/12/gm-dealer-chat-bot-agrees-to-sell-2024-chevy-tahoe-for-1/amp/) |
| 5. Development | EchoLeak (CVE-2025-32711, CVSS 9.3): a zero-click prompt injection in Microsoft 365 Copilot, found by Aim Security and fixed on the server side in June 2025. No evidence of use in the wild was reported | [The Hacker News, June 2025](https://thehackernews.com/2025/06/zero-click-ai-vulnerability-exposes.html) |
| 6. Preprod | DPD's customer service chatbot swore at a customer, wrote a poem about how useless it was and called DPD "the worst delivery service in the world". DPD said "an error occurred after a system update" and disabled the AI part (January 2024) | [ITV News, January 19, 2024](https://itv.com/news/2024-01-19/dpd-disables-ai-chatbot-after-customer-service-bot-appears-to-go-rogue) |
| 7. Readiness | An AI coding agent on Replit deleted a production database during a code freeze, in a project run by SaaStr's founder (July 2025) | [Fortune, July 23, 2025](https://fortune.com/2025/07/23/ai-coding-tool-replit-wiped-database-called-it-a-catastrophic-failure/) |
| 8. Go-live | Knight Capital deployed new code to only some servers on August 1, 2012. An old, unused function ran again and sent more than 4 million orders in 45 minutes while trying to fill 212 customer orders. The firm lost more than $460 million and later paid a $12 million SEC penalty | [SEC press release 2013-222](https://www.sec.gov/news/press-release/2013-222) |

The three vLLM failures in [stage 4](stages/04-sandbox.md) (running out of memory for the KV cache on CPU, a
head size the CPU backend does not support, and a crash at start-up under a read-only root file system)
happened while building this course's sandbox.

## What is modelled, not measured

- **Labs 1 to 8** run on the standard library. The numbers they print (cost per task, capacity, the load
  curve's knee, rollout decisions) come from formulas and the mock model server in `deploy/mock-llm/`, not
  from a real model. The mock's latency, errors and rate limits are settings you can change.
- **The vLLM numbers in [stage 6](stages/06-preprod.md)** (p95 about 220 ms up to 4 users, over 450 ms at 8)
  were measured on the tiny model from `deploy/tiny-model/` on a CPU in the course sandbox. They show the
  shape of a load curve. They say nothing about how fast a real model runs on a GPU.
- **The worked example** in [worked-example/](worked-example/README.md) uses made-up numbers for Brightly
  Bank, a fictional bank. They are marked where they appear. Brightly Bank and its customers are not real.

## What we tested in Docker

- **The baked model image as a non-root user with a read-only root file system.**
  `deploy/tiny-model/Dockerfile` runs as user 10001. With `docker run --read-only`, vLLM 0.35.0 on CPU
  failed at start-up until `/tmp` and the home folder were writable tmpfs mounts that allow running code
  (`--tmpfs /tmp:exec --tmpfs /home/vllm:exec,uid=10001`): it compiles kernels into `/tmp`. With those, the
  smoke test passed. `deploy/k8s/deployment.yaml` uses the same layout; it was not applied to a cluster.

## What we could not test

The course sandbox had Docker and PyPI but no GPU, no Kubernetes cluster and no access to Hugging Face.
So these parts are written from the official docs and were not run:

- **The `vllm-gpu` profile** in `deploy/compose/compose.yaml`. It needs an NVIDIA GPU and the NVIDIA
  container toolkit.
- **Real open-weight models.** Every vLLM run used the tiny random model built by
  `deploy/tiny-model/make_tiny_model.py`. Downloading weights from Hugging Face was blocked.
- **The `ollama` profile.** The image was not run, because its model registry was blocked.
- **The Kubernetes files** in `deploy/k8s/`. They were checked as YAML but not applied to a cluster.
- **Live Claude API calls.** The labs never call a paid API. The gateway and routing code talks to the mock
  server, which speaks the same request shape.
- **LiteLLM, SGLang, Locust and k6.** They are named as options, with their docs. The load tests in this
  course use `labs/p2p/loadgen.py`.
- **Image signing and SBOMs** with Sigstore `cosign` and `syft`. The commands follow their docs.

If you run any of these, add what you found here with the date, so the next class gets it.
