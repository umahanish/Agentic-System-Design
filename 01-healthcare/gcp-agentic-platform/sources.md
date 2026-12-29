# Sources

[Back to the build guide](README.md). Checked December 29, 2026 unless a date says otherwise.

## Google Cloud
- [Cloud Healthcare API regions](https://docs.cloud.google.com/healthcare-api/docs/regions): `me-central1` (Doha) listed; all data stores in a dataset share its region
- [Memorystore for Redis regions and zones](https://docs.cloud.google.com/memorystore/docs/redis/regions): `me-central1` with zones a, b and c
- [Agent Platform locations for machine learning services](https://docs.cloud.google.com/vertex-ai/docs/general/locations): me-central1 has Vector Search, custom training and inference; Agent Runtime not listed there
- [Agent Platform generative AI locations](https://docs.cloud.google.com/gemini-enterprise-agent-platform/resources/locations): Gemini models listed for the Middle East group (Tel Aviv, Doha, Dammam)
- [Gemini model versions and lifecycle](https://docs.cloud.google.com/gemini/platform/models/model-versions): `gemini-4-argon`, `gemini-3.8-flash`, `gemini-3.5-flash-lite` generally available
- [Gemini API models](https://ai.google.dev/gemini-api/docs/models): `gemini-4-argon`, `gemini-3.8-flash` and `gemini-3.5-flash-lite` listed as stable model ids
- [Gemini 3.8 Flash model page](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/gemini/3-8-flash): model id `gemini-3.8-flash`
- [Name changes from previous versions](https://docs.cloud.google.com/gemini/platform/name-changes?hl=en) (updated December 8, 2026): Vertex AI, then Gemini Enterprise Agent Platform, then the Gemini platform; Agent Engine is now Agent runtime; Vector Search is Vector search in Gemini
- [Gemini 4 Argon on Google Cloud](https://cloud.google.com/blog/products/ai-machine-learning/gemini-4-argon-available-on-google-cloud) (October 13, 2026)
- [Gemini 1.5 Flash 002 retirement thread](https://discuss.ai.google.dev/t/gemini-1-5-flash-002-discontinuation-date-is-september-24-2025-its-too-short-we-hopt-at-least-5-years/47703): September 24, 2025
- [Introducing Gemini Enterprise Agent Platform](https://cloud.google.com/blog/products/ai-machine-learning/introducing-gemini-enterprise-agent-platform/) (April 22, 2026): "the evolution of Vertex AI" (also in the Production LLM Blueprint's sources)
- [Apigee locations](https://docs.cloud.google.com/apigee/docs/locations): Doha (`me-central1`) listed as a runtime region and an analytics region; Qatar control plane jurisdiction `qa` (single region `me-central1`, endpoint `qa-apigee.googleapis.com`). Read December 29, 2026 from Google's documentation mirror at [docs.cloud.google.cn](https://docs.cloud.google.cn/apigee/docs/locations), because the docs.cloud.google.com page was too long to read in full
- [Cloud Armor custom rules language](https://docs.cloud.google.com/armor/docs/rules-language-reference?hl=en): `int()`, `has()`, `origin.region_code`, `evaluatePreconfiguredWaf`, OWASP CRS 4.22 rule sets such as `sqli-v422-stable`
- [Gen AI evaluation with the GenAI client](https://cloud.google.com/vertex-ai/generative-ai/docs/models/evaluation-genai-sdk): `vertexai.Client().evals.evaluate`; `RubricMetric.GENERAL_QUALITY` and `SAFETY` checked in `google-cloud-aiplatform` 2.13.0

## Law
- [Chambers Data Protection & Privacy 2026: Qatar](https://chambers.com/practice-guides/guides/data-protection-privacy-2026/qatar/law-and-practice): PDPPL Article 16 (special nature, prior permission), Article 15 (transfers), regulators named
- [Simmons & Simmons: Qatar introduces a law on personal data protection](https://www.simmons-simmons.com/en/publications/ck0bhphy2o64h0b33fg2coqvd/14-data-protection-update-qatar-introduces-a-law-on-personal-data-protection)
- HIPAA: US Department of Health and Human Services, Summary of the HIPAA Security Rule (hhs.gov)

## Tools the checks were run with
- Terraform 1.17.3 with `hashicorp/google` 8.12.0 (`terraform validate`, all three roots)
- kubeconform 0.8.0 with the Kubernetes 1.35.0 schemas and the datreeio CRDs catalog (27 resources valid)
- OpenTelemetry Collector Contrib 0.148.0 (`otelcol-contrib validate`)
- fastmcp 4.2.12 and google-genai 3.12.0 (orchestrator and MCP server talking over streamable HTTP)
