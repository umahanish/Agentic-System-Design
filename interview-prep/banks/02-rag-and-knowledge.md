# Bank 2: RAG and knowledge

Scenarios about getting the right knowledge to the model: retrieval quality, freshness, permissions,
documents that are hard to parse, and when retrieval is the wrong tool.

### RG-01: The answer is in the index but the bot gets it wrong
**Role:** Architect, FDE · **Level:** Core (4 to 6 years) · **Time:** 10 minutes

> **Scenario:** An internal IT helpdesk bot uses RAG over 4,000 knowledge articles. Users report wrong
> answers. In 7 of 10 complaints you checked, the right article is in the index. How do you find and fix
> the problem?

**What the interviewer is testing:** splitting a RAG failure into retrieval and generation, and fixing
each with measurement.

**Model answer**

1. **Split the pipeline.** A wrong answer has one of three causes: the right chunk was not retrieved,
   it was retrieved but ranked too low to be used, or it was in the context and the model still answered
   wrongly. Log the retrieved chunk IDs for every answer so you can tell which.
2. **Build a retrieval eval.** Take 200 real questions and label the article that answers each. Measure
   **recall@k** (is the right chunk in the top k) and **MRR** (how high it ranks). This takes a day and
   pays for itself immediately.
3. **Typical retrieval fixes.** Chunk by section heading instead of fixed size, so a step list is not
   cut in half; add the article title to each chunk; use **hybrid search** (keyword plus vector) because
   error codes and product names match badly on embeddings alone; add a **reranker** on the top 30 to
   choose the best 5; rewrite the user question into a search query.
4. **Generation fixes.** If the chunk was there, tighten the instruction: answer only from the given
   articles, quote the step, say "I don't know" when the articles don't cover it. Check
   **faithfulness**: every claim is supported by a retrieved chunk.
5. **Close the loop.** Add each complaint to the eval set. Track recall@5, faithfulness and the user
   thumbs-down rate per release.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Separates retrieval, ranking and generation failures with logs | "Switch to a better embedding model" as the first step |
| Builds a labelled retrieval eval with recall@k | Judges by reading a few answers |
| Uses hybrid search and reranking for codes and names | Vector search only |
| Checks faithfulness of the final answer | Assumes good retrieval means a good answer |

**Follow-ups**

- How do you choose the chunk size, and how would you test the choice?
- Two articles contradict each other. What should the bot do?
- How do you keep the eval set honest as articles change?

**Go deeper:** [RAG service and ingestion](../../00-reference-architecture/02-component-lld.md#11-rag-service-and-ingestion) ·
[Retrieval in context engineering](../../beyond-prompt-engineering/01-context-engineering/README.md#4-retrieval-getting-the-right-knowledge-in)

### RG-02: Yesterday's policy, today's answer
**Role:** Architect · **Level:** Core (4 to 6 years) · **Time:** 10 minutes

> **Scenario:** A bank's assistant answered with last week's fee schedule after the fees changed on
> Monday. The vector index is rebuilt every Sunday night, and there is a semantic cache in front of the
> model. Redesign for freshness.

**What the interviewer is testing:** data freshness, change data capture (CDC) and cache invalidation.

**Model answer**

1. **Classify the facts.** Some facts must be **live** (balances, fees in force today, flight status):
   read them through a tool from the system of record, never from an index. Some can be **indexed**
   (explanations, how-to guides) with a freshness SLO.
2. **Index on change, not on a schedule.** Use CDC or the content system's publish events to re-embed
   only the changed documents within minutes. Store a version and an `effective_from` date on every
   chunk; filter out superseded versions at query time.
3. **Invalidate the cache by source.** Tag every cached answer with the document IDs and versions it
   used. When a document changes, evict every answer that depended on it. Do not cache answers that
   depend on live or personal data at all.
4. **Set and watch an SLO.** For example "99% of policy changes are searchable within 15 minutes".
   Alert on CDC lag.
5. **Test it.** A freshness test changes a document in staging and checks that the bot's answer changes
   within the SLO.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Moves time-sensitive facts to live tool calls | Rebuilds the index more often |
| Uses CDC or publish events with versions | Nightly full re-index |
| Invalidates the cache by source document | Short TTL on the whole cache |
| Sets a freshness SLO and alerts on lag | No measurement of staleness |

**Follow-ups**

- A fee change is announced today but effective next month. How do you answer both "what is the fee" and "what will it be"?
- How big can the cache hit rate be once you exclude personal answers?
- What does the bot say if the live tool is down?

**Go deeper:** [Data freshness with CDC](../../00-reference-architecture/02-component-lld.md#13-data-freshness-with-cdc) ·
[Semantic cache](../../00-reference-architecture/02-component-lld.md#4-semantic-cache)

### RG-03: The HR bot that shows everyone's salary band
**Role:** Architect, FDE · **Level:** Senior (6 to 8 years) · **Time:** 15 minutes

> **Scenario:** An enterprise search assistant indexes SharePoint, Confluence and HR documents. During a
> pilot, a junior employee asked "what is the salary band for directors?" and got the answer from a
> restricted HR file. Fix it, and explain how you would prove it is fixed.

**What the interviewer is testing:** permission-aware retrieval, identity propagation and security
testing.

**Model answer**

1. **Stop the leak now.** Remove restricted sources from the index or block the assistant for HR
   content until the fix is in. Check logs for who else retrieved restricted chunks.
2. **Carry permissions into the index.** At ingestion, store each chunk's access control list (users,
   groups, labels) from the source system. Sync permission changes through events, as with content.
3. **Filter before the model sees anything.** At query time, use the **end user's identity** (not a
   service account) and apply the ACL filter inside the search, before ranking. Never retrieve broadly
   and "ask the model not to mention" restricted content.
4. **Defence in depth.** Keep highly sensitive sources (payroll, health, legal holds) out of the general
   index entirely; serve them through dedicated tools with their own authorization. Add an output check
   for sensitive patterns.
5. **Prove it.** Build a permission test suite: synthetic users in different groups ask questions whose
   answers live only in documents they cannot read. The test passes only if retrieval returns nothing
   restricted. Run it on every index or connector change. Also test permission revocation: remove a user
   from a group and check how fast access stops.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Filters by the end user's ACL inside retrieval | Adds "do not reveal confidential data" to the prompt |
| Syncs permission changes, not just content | Copies permissions once at first ingestion |
| Keeps the most sensitive sources out of the shared index | Indexes everything for convenience |
| Proves the fix with a synthetic-user test suite | Tests with their own admin account |

**Follow-ups**

- The semantic cache stored an answer built from a restricted document. What now?
- Permissions in the source system are themselves wrong ("everyone" on HR folders). Whose problem is that?
- How do you handle documents whose permissions come from nested groups with 50,000 members?

**Go deeper:** [Data protection](../../00-reference-architecture/03-security-and-guardrails.md#5-data-protection) ·
[Zero trust for agents](../../problem-to-production/deep-dives/zero-trust.md#1-the-principles-applied-to-an-agent)

### RG-04: Wrong numbers from annual reports
**Role:** FDE · **Level:** Core (4 to 6 years) · **Time:** 10 minutes

> **Scenario:** A finance team at a client uses your assistant to compare figures across 200 annual
> reports (PDFs with tables). It often gives the wrong revenue or mixes up years. The client asks you to
> fix it this week.

**What the interviewer is testing:** knowing when text retrieval is the wrong tool, and practical
document processing.

**Model answer**

1. **Find where it breaks.** Look at the extracted text for the failing reports. Tables flattened into
   text lose rows and columns, so "2025 | 2024" becomes a stream of numbers. This is usually a parsing
   problem, not a model problem.
2. **Extract tables as tables.** Use a layout-aware parser or a vision-capable model to turn each table
   into structured rows with the column headers, units, currency and year. Keep a link to the page.
3. **Use the right query path.** Numeric questions ("compare revenue 2023 to 2025 for these five
   companies") go to a structured store (a table or SQL database) through a query tool. Narrative
   questions ("what risks did they mention?") stay on RAG. A router decides.
4. **Check the numbers in code.** Calculations (growth, totals) are done in code, not by the model. The
   answer shows the source page for each number.
5. **Prove it to the client.** Agree 50 test questions with their analysts, with expected values.
   Report accuracy before and after. Flag reports where extraction confidence is low for human review.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Looks at the extracted text and finds the parsing loss | Tries a bigger model first |
| Extracts tables into structured data with units and years | Keeps chunking flattened text |
| Routes numeric questions to a query tool and does maths in code | Lets the model add up numbers |
| Agrees a test set with the client's own analysts | Declares it fixed after a demo |

**Follow-ups**

- Some reports are scanned images. What changes?
- Two reports use different fiscal year ends. How do you compare them?
- How do you explain to the client why this took more than "changing the prompt"?

**Go deeper:** [Starter code domains](../../implementations/README.md)

### RG-05: "Just fine-tune it on our manuals"
**Role:** FDE · **Level:** Core (4 to 6 years) · **Time:** 10 minutes

> **Scenario:** A manufacturing client insists you fine-tune a model on their 10,000 pages of equipment
> manuals so the assistant "knows" them. The manuals change every quarter. How do you respond?

**What the interviewer is testing:** the honest trade-off between prompting, retrieval and fine-tuning,
explained to a customer.

**Model answer**

1. **Find the real goal.** Ask what the client wants the assistant to do better: know facts, follow a
   format, use their terms, or be cheaper. Each has a different fix.
2. **Explain the trade-off plainly.** Fine-tuning changes *behaviour and style* well; it is a poor way
   to add *facts* that change. Facts learned in weights cannot be cited, are hard to update, and can be
   recalled wrongly with confidence. Retrieval gives current facts with page references.
3. **Recommend a sequence.** Start with RAG over the manuals plus a good system prompt. Measure on 100
   real technician questions. If answers are right but the format or terminology is off, consider
   fine-tuning a smaller model for style later, still with retrieval for facts.
4. **Use their own numbers.** Quarterly updates mean a fine-tune every quarter (data prep, training,
   evals, deployment) versus re-indexing changed pages in minutes.
5. **Agree success criteria** with the client before building, so the decision is about results, not
   opinions.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Asks what problem the fine-tune is meant to solve | Agrees to fine-tune because the client asked |
| Explains facts versus behaviour in plain words | Says "fine-tuning is outdated" |
| Proposes a measured sequence with a decision point | Refuses without an alternative |
| Uses the client's update cycle in the argument | Ignores how often the content changes |

**Follow-ups**

- When would you recommend fine-tuning?
- What would you need from the client to fine-tune well?
- How does a long-context model change this conversation?

**Go deeper:** [Model supply: choosing and adapting a model](../../problem-to-production/deep-dives/model-supply.md#1-building-a-model-usually-means-choosing-and-adapting-one)

### RG-06: Arabic and English in the same knowledge base
**Role:** Architect, FDE · **Level:** Senior (6 to 8 years) · **Time:** 15 minutes

> **Scenario:** A government services assistant must answer in Arabic and English. About 60% of
> documents are in Arabic, 40% in English, and some only exist in one language. Users mix languages in one
> question. Design retrieval and answering, and say how you would test it.

**What the interviewer is testing:** multilingual retrieval, evaluation per language, and respect for
users who are not served by English-first designs.

**Model answer**

1. **Retrieve across languages.** Use a multilingual embedding model so an Arabic question can find an
   English document and the other way round. Add keyword search per language with the right
   tokenisation and normalisation (for Arabic: letter variants, diacritics, prefixes).
2. **Answer in the user's language,** while quoting the source in its own language where precision
   matters (a legal clause). Say when the answer comes from a document only available in the other
   language.
3. **Watch the hard cases.** Names, transliterations (several Latin spellings of one Arabic name),
   numbers and dates in both scripts, and dialect versus Modern Standard Arabic in user questions.
4. **Evaluate per language.** Separate test sets for Arabic, English and mixed questions, with native
   speakers labelling. Report recall@k and answer quality per language: an average hides a weak
   language.
5. **Cost and latency.** Arabic text can take more tokens per word than English with some tokenisers.
   Measure tokens per answer per language before you size the budget.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Uses cross-lingual retrieval plus language-aware keyword search | Translates everything to English first and hopes |
| Evaluates each language separately with native speakers | Reports one blended accuracy number |
| Handles transliteration, numerals and dialects | Ignores script and spelling variants |
| Measures token cost per language | Assumes English token counts |

**Follow-ups**

- An Arabic and an English version of the same policy disagree. Which one wins?
- How would you handle right-to-left text in the UI and in citations?
- Would you translate documents at ingestion time? What does it cost and risk?

**Go deeper:** [Production readiness, guardrails in production](../../00-reference-architecture/05-production-readiness.md#4-guardrails-in-production)

### RG-07: Questions that need three lookups
**Role:** Architect · **Level:** Senior (6 to 8 years) · **Time:** 15 minutes

> **Scenario:** Analysts ask questions like "Which of our suppliers in the region had a quality incident
> last year and also have a contract renewing this quarter?" Single-shot RAG fails. The team proposes a
> "GraphRAG" platform. What do you recommend?

**What the interviewer is testing:** multi-hop questions, agentic retrieval, and choosing structure
over fashion.

**Model answer**

1. **Look at what the question needs.** It joins three facts from different systems: suppliers by
   region, incidents by date, contracts by renewal date. That is a **join over structured data**, not a
   semantic search.
2. **First choice: tools over the systems of record.** Give the agent query tools (supplier directory,
   incident system, contract system), or a governed SQL view, and let it plan the steps. Results are
   exact and current.
3. **Agentic retrieval for text-heavy hops.** When some hops are in documents (incident reports), let
   the agent retrieve iteratively: decompose the question, retrieve per sub-question, combine. Put a
   budget on the number of retrieval rounds.
4. **When a knowledge graph helps.** If many questions are about relationships between entities across
   unstructured text, extracting entities and relations into a graph can help. It adds an extraction
   pipeline to build and keep correct, so adopt it for a proven set of questions, not as a platform
   first.
5. **Decide with an eval.** Collect 100 real multi-hop questions with answers. Compare tools-plus-agent,
   iterative RAG and a graph prototype on accuracy, latency and cost.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Notices the question is a structured join | Builds a graph platform first |
| Prefers exact tools over systems of record | Embeds database rows into a vector index |
| Bounds iterative retrieval with a budget | Lets the agent search until it is satisfied |
| Picks the approach with a multi-hop eval | Chooses by vendor demo |

**Follow-ups**

- How do you stop the agent from writing a SQL query that scans a billion rows?
- How would you show the analyst how the answer was built?
- What does the graph extraction pipeline get wrong, and how would you measure it?

**Go deeper:** [From LLM to graph](../../llm-to-graph/lesson.md#5-the-ladder-is-not-a-staircase-you-must-climb)

### RG-08: Citations that point to nothing
**Role:** Architect, FDE · **Level:** Core (4 to 6 years) · **Time:** 10 minutes

> **Scenario:** A legal research assistant must cite its sources. Lawyers found that 4% of citations
> point to a paragraph that does not say what the answer claims, and a few point to documents that do not
> exist. The legal team wants it fixed before wider rollout.

**What the interviewer is testing:** grounding, citation checks in code, and the cost of a wrong
citation in a high-stakes domain.

**Model answer**

1. **Never let the model invent a reference.** Give each retrieved passage an ID. The model may only
   cite those IDs. Code turns IDs into document names and links, so a non-existent document cannot
   appear.
2. **Check support.** After generation, verify each cited claim against its passage: exact quote
   matching where the answer quotes, and an entailment check (a small model or classifier judging
   "does this passage support this sentence?") for paraphrases. Remove or flag unsupported sentences.
3. **Prefer quotes for legal text.** Ask for the exact clause with its citation, then the explanation.
   Lawyers trust quotes they can check.
4. **Show uncertainty.** If support is weak, say so and show the passages instead of a confident
   summary.
5. **Measure the right thing.** Citation precision (cited passage supports the claim) and citation
   recall (claims that needed a citation have one), on a lawyer-labelled set. Set a release gate, for
   example precision above 99% on that set.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Restricts citations to retrieved IDs, resolved in code | Asks the model to "cite accurately" |
| Verifies support after generation | Trusts the citation if the document exists |
| Prefers exact quotes for legal text | Accepts paraphrase without checks |
| Sets a release gate on citation precision | Ships with "4% is low" |

**Follow-ups**

- The entailment checker itself is wrong 2% of the time. How do you handle that?
- What does the user see when a sentence is removed?
- How do you test against a lawyer who asks a question with a false premise?

**Go deeper:** [Output guardrails](../../00-reference-architecture/02-component-lld.md#15-output-guardrails)
