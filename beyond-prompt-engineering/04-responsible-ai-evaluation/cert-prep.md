# Stage 4 cert prep: Google Cloud Generative AI Leader

**Certification:** Google Cloud Certified Generative AI Leader.
**Checked on:** December 12, 2026, against the [certification page](https://cloud.google.com/learn/certification/generative-ai-leader) and the [exam guide PDF](https://services.google.com/fh/files/misc/generative_ai_leader_exam_guide_english.pdf).

| Fact | Value (from the certification page) |
|---|---|
| Length | 90 minutes |
| Format | 50 to 60 multiple-choice questions |
| Fee | $99 plus tax where it applies |
| Languages | English, Japanese, Spanish, Portuguese |
| Delivery | Online-proctored, or onsite at a test centre |
| Valid for | 3 years |
| Prerequisites | None |

Google updates its outlines and product names. Re-read the exam guide before you book.

## Why this certificate sits at stage 4

It is a business-level exam, not a coding one. It asks whether you can choose, improve and govern a generative AI solution: limitations and how to reduce them, grounding, prompt techniques, secure AI and responsible AI. Those are exactly the habits stage 4 practises with evidence. The Google product sections are the part this course does not teach, so plan extra study time for them.

## Exam sections, mapped to this course

The topics column summarizes the exam guide in our own words.

| Section (weight) | Topics | Where this course teaches it |
|---|---|---|
| 1. Fundamentals of gen AI (about 30%) | Core terms (foundation, multimodal and diffusion models, LLMs, prompt engineering); types of machine learning; the ML lifecycle; choosing a model by modality, context window, security, cost and customization; structured versus unstructured and labelled versus unlabelled data; layers of the landscape (infrastructure, models, platforms, agents, applications); Google's model families (Gemini, Gemma, Imagen, Veo) | Stage 1 [lesson](../01-context-engineering/README.md) (context windows, grounding); stage 5 [lesson](../05-ai-business-problem-solving/README.md) (choosing a model on cost); model families are self-study |
| 2. Google Cloud's gen AI offerings (about 35%) | Google Cloud's strengths and AI infrastructure; prebuilt offerings for work (Gemini app, Gemini Enterprise, Gemini for Google Workspace); customer experience offerings (search, Customer Engagement Suite); developer offerings (Model Garden, RAG offerings, custom agents); how agents use tools, and the Google Cloud APIs they call | Concepts: stage 2 (workflows), stage 3 (agents and tools). The products themselves are self-study: this is the biggest section, so give it the most time |
| 3. Techniques to improve model output (about 20%) | Limitations (data dependence, knowledge cut-off, bias, hallucination, edge cases) and fixes (grounding, RAG, prompt engineering, fine-tuning, human in the loop); monitoring (versioning, KPIs, drift); prompting techniques (zero-, one- and few-shot, role prompting, chaining, chain-of-thought, ReAct); grounding on first-party, third-party and world data; sampling settings (temperature, top-p, output length, safety settings) | Stage 1 lesson (grounding, RAG, "I don't know"); this stage's [lesson](README.md) (golden set, judge, regression gate); stage 3 (ReAct-style tool loop, human approval) |
| 4. Business strategies (about 15%) | Implementing a solution: requirements, constraints, choosing, integrating and measuring impact; secure AI across the lifecycle, Google's Secure AI Framework (SAIF) and Google Cloud security tools; responsible AI: transparency, privacy (anonymization, pseudonymization), data quality, bias and fairness, accountability and explainability | This stage (privacy, red-teaming, scorecard); stage 5 (measuring impact, ROI) |

## How the course concepts translate to the exam's words

| In this course | Exam vocabulary |
|---|---|
| Golden set and scorecard | KPIs, measuring impact, continuous monitoring |
| System A, B, C comparison | Mitigating limitations with grounding and RAG |
| Replacing names and emails with tokens before the model sees them (`pii.redact`) | Pseudonymization (reversible) versus anonymization (not reversible) |
| Red-team cases | Secure AI, SAIF's adversarial testing |
| Approval step before an action | Human in the loop |
| Release gate on every change | Versioning and monitoring for drift |
| Tool loop in stage 3 | ReAct, agents using tools |

## Study plan (three weeks, about 10 hours)

1. Read the exam guide once and highlight every product name you could not explain in one sentence.
2. Work through Google Cloud's free learning path linked from the certification page.
3. For each highlighted product, write one line: what problem it solves, who uses it, and which stage of this course it resembles.
4. Re-run this stage's demo and say out loud which exam topic each scorecard column proves.
5. Use the self-check below.

## Self-check

- [ ] I can name five limitations of generative AI models and one way to reduce each.
- [ ] I can explain RAG to a manager in two sentences, and say why it reduces hallucination but does not remove it.
- [ ] I can tell zero-shot, few-shot, role prompting, chaining and chain-of-thought apart, with an example of each.
- [ ] I can explain what lowering temperature does and when I would do it.
- [ ] I can explain the difference between anonymization and pseudonymization, and which one our stage 4 system C uses.
- [ ] I can describe what SAIF is for and give one example of an attack it helps defend against.
- [ ] I can name the layers of the gen AI landscape and give a Google Cloud example of each.
- [ ] I can say which Google offering fits: an internal knowledge search, a customer contact centre, a developer building a custom agent.
- [ ] I can say how I would measure whether a gen AI solution succeeded, in business terms.

## Practice questions (written for this course, not from the exam)

1. An assistant gives fluent answers that sometimes cite policies that do not exist. Which technique most directly reduces this?
   a) Raising temperature b) Grounding answers in retrieved company documents c) A longer system prompt d) A larger model
2. A team replaces customer names with tokens and keeps a lookup table so names can be restored in the reply. What is this?
   a) Pseudonymization b) Anonymization c) Fine-tuning d) Prompt chaining
3. Accuracy on the golden set dropped from 100% to 90% after a prompt change. Which practice would have caught it before release?
   a) Few-shot prompting b) A bigger context window c) A regression gate on every change d) Disabling safety settings
4. A model must answer questions about a policy published yesterday. What limitation is this, and the best fix?
   a) Bias; fine-tuning b) Edge cases; more examples c) Hallucination; lower top-p d) Knowledge cut-off; grounding with retrieval
5. Leadership asks whether the pilot was worth it. Which evidence is strongest?
   a) Users said they liked it b) Measured change in a business KPI against a baseline c) The number of prompts written d) The model's benchmark scores

**Answers:** 1 b, 2 a, 3 c, 4 d, 5 b.
