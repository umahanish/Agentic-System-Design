# Sources

Everything below was checked on **December 13, 2026**. Re-check before you use a number for a budget or a purchase.

| Fact | Where it came from |
|---|---|
| Claude API prices: input, output, cache writes (1.25× for 5 minutes, 2× for 1 hour), cache reads, Batch API 50% off and stacking with caching, Haiku 5.5 long-prompt price, fast mode prices | [Claude pricing page](https://platform.claude.com/docs/en/about-claude/pricing) |
| Fast mode: up to 2.5× output speed, no TTFT gain, separate cache, not with Batch | Claude API documentation on fast mode |
| Minimum cacheable prompt length (512 tokens on current models) | Claude API documentation on prompt caching |
| TGI is in maintenance mode and recommends vLLM, SGLang, llama.cpp and MLX | [TGI repository README](https://github.com/huggingface/text-generation-inference) |
| vLLM v0.33.0 (November 2, 2026) features: speculative decoding (EAGLE, MTP, n-gram), fp8 and NVFP4 KV cache, prefix caching, KV connectors (NIXL, Mooncake) | [vLLM releases](https://github.com/vllm-project/vllm/releases) |
| SGLang and RadixAttention | [SGLang repository](https://github.com/sgl-project/sglang) |
| H100 SXM and H200 memory and bandwidth | NVIDIA product pages (they quote sparse TFLOPS, which are 2× the dense figures used here) |
| Dense TFLOPS for H100, H200, B200 and MI300X; B200 and MI300X memory and bandwidth | SemiAnalysis chip comparison table, cross-checked with the vendor pages |
| Claude API prices re-checked for lesson 8 on **December 14, 2026** (unchanged from December 13) | [Claude pricing page](https://platform.claude.com/docs/en/about-claude/pricing) |
| Exact Claude token counts with the `count_tokens` endpoint; newer Claude tokenizers give different counts, so other vendors' tokenizers do not apply | Claude API documentation on token counting |
| The STE style rule in `prompts/ste-system-prompt.txt` | Supplied by the repository owner, based on the ASD-STE100 Simplified Technical English standard. The lab's linter is a teaching heuristic, not an ASD-STE100 checker |
| Claude API prices re-checked for lesson 9 on **December 14, 2026** (unchanged) | [Claude pricing page](https://platform.claude.com/docs/en/about-claude/pricing) |
| The four-pillar framing of token economics (utility, demand, supply, monetization) | The introduction of an NVIDIA training course, shared by the repository owner. Lesson 9's text, numbers, diagrams and lab are this module's own |
| Lab 10: Claude Haiku 5.5 and Sonnet 5.5 prices, structured output with a JSON schema (`output_config.format`), `effort`, server-side fallbacks on refusal, and Sonnet 5.5 and Haiku 5.5 rejecting sampling settings, checked **December 14, 2026** | Claude API documentation and the [Claude pricing page](https://platform.claude.com/docs/en/about-claude/pricing) |
| Lab 10's audit node: Claude Opus 5.5 price ($4 in, $20 out per million tokens), adaptive thinking that cannot be turned off, default effort `medium`, streaming, and server-side fallbacks, checked **December 14, 2026** | Claude API documentation and the [Claude pricing page](https://platform.claude.com/docs/en/about-claude/pricing) |
| Lab 10's six steps and four-node architecture (triage SLM, frontier rewriter, linter with a small active-voice model and at most 2 retries, reasoning-model audit, with TTFT and TPOT goals per node) | A diagram and a six-step outline shared by the repository owner. Its Claude 3.5, Claude 3.7 and GPT model names were replaced with current Claude models; its TTFT and TPOT goals are shown as goals, not measurements |
| Lab 10's audit checklist in `prompts/clinical-audit-checklist.txt` | Written for this module as teaching material. It is not an FDA or EMA standard operating procedure and has not been reviewed by a regulatory expert |
| Lab 10: `StateGraph`, `START`, `END`, conditional edges and reducers | [LangGraph documentation](https://langchain-ai.github.io/langgraph/), tested with langgraph 1.3.3 |
| Lab 10's clinical word list, prompt addendum and sample texts | Written for this module as teaching material, from a learner's example. Not reviewed by a clinician or a regulatory expert |
| Llama 3.1 8B and Llama 3.3 70B layers, heads, KV heads and head size | Each model's `config.json` on Hugging Face |

## What is modelled, not measured

The lab numbers (TTFT, TPOT, throughput, goodput, replicas) come from the roofline model and simulator in `labs/infer/`. They use 80% of peak bandwidth and 50% of peak FLOPs as realistic efficiency defaults (`DEFAULT_MBU` and `DEFAULT_MFU` in `labs/infer/roofline.py`). Treat them as teaching estimates and load-test a real server before you size a deployment.

Lesson 9's use cases, values per task, success rates, usage, growth and seat prices are **example inputs** for teaching, set in `labs/infer/economics.py`. They are not market data. Replace them with your own.

GPU hourly prices are deliberately **not** in this module. They vary by cloud, region and commitment, so the cost lab takes them as an input.
