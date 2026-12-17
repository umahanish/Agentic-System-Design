# Bank 7: ML fundamentals in scenario form

Agentic AI interviews still test classical machine learning, because agents sit next to fraud models,
ranking models and classifiers, and because the same mistakes (leakage, drift, the wrong metric) break
LLM systems too. Each scenario below asks for judgement, not formulas, but a strong answer can name
the formula when asked.

### ML-01: 99% accurate and useless
**Role:** Architect, FDE · **Level:** Core (4 to 6 years) · **Time:** 10 minutes

> **Scenario:** A team reports that its new fraud model is 99.2% accurate. Fraud is 0.5% of
> transactions. The fraud operations lead says it catches almost nothing. Explain, and say how you would
> evaluate and tune it.

**What the interviewer is testing:** metrics for imbalanced classes and choosing a threshold by
business cost.

**Model answer**

1. **Explain the trap.** A model that predicts "not fraud" for everything is 99.5% accurate here.
   Accuracy hides the minority class.
2. **Use the right metrics.** **Precision** (of transactions flagged, how many are fraud) and **recall**
   (of fraud, how much we catch), the precision-recall curve and its area (PR-AUC), which is more
   informative than ROC-AUC when positives are rare.
3. **Pick the threshold by cost.** A missed fraud costs the loss amount; a false alarm costs an analyst's
   review time and customer friction. Choose the threshold that minimises expected cost, within analyst
   capacity (for example "the team can review 2,000 alerts a day").
4. **Improve the model if needed:** class weights or careful resampling in training, better features
   (velocity, device, merchant history), and evaluation on a time-based split.
5. **Report in business terms:** fraud value caught per day and alerts per analyst, not accuracy.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Shows why accuracy misleads on rare classes | Celebrates 99.2% |
| Uses precision, recall and PR curves | Uses accuracy or ROC-AUC alone |
| Sets the threshold from costs and capacity | Leaves the threshold at 0.5 |
| Reports value caught and analyst load | Reports only model metrics |

**Follow-ups**

- Labels arrive 60 days later (chargebacks). How does that affect training and monitoring?
- Would you oversample with SMOTE? What can go wrong?
- How would an LLM agent fit next to this model in the investigation workflow?

**Go deeper:** [Banking scenario](../../02-banking/README.md)

### ML-02: Great offline, poor in production
**Role:** Architect, FDE · **Level:** Core (4 to 6 years) · **Time:** 10 minutes

> **Scenario:** A model that predicts whether a support ticket will escalate scored 0.94 AUC in
> validation. In production it performs close to random. The data scientist used a random 80/20 split
> of the last two years of tickets. What went wrong?

**What the interviewer is testing:** data leakage and correct validation design.

**Model answer**

1. **Suspect leakage.** A feature that is only known *after* the outcome, for example "number of
   agent replies", "ticket closed by tier-2" or a status field updated at escalation. The model learned
   the answer from the future.
2. **Suspect the split.** A random split puts tickets from the same customer or the same incident in
   both train and test, and lets the model learn from the future. Time-ordered data needs a **time-based
   split** (train on older, test on newer), and grouped data needs **group splits** (by customer or
   incident).
3. **Check feature availability.** For each feature, ask "what is its value at the moment we predict?"
   Rebuild the training set as a point-in-time snapshot.
4. **Re-validate** with the proper split. Expect a lower but honest score.
5. **Guard the process:** a feature review checklist, point-in-time feature retrieval, and a shadow run
   in production before trusting a model.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Names leakage and gives concrete leaking features | Says the model is over-fitted and adds regularisation |
| Uses time-based and group-based splits | Keeps the random split |
| Builds point-in-time training data | Uses current table values |
| Shadows in production before trusting | Deploys on the offline score |

**Follow-ups**

- How do you detect leakage automatically?
- The same leakage risk exists in LLM evals. Where?
- What is the difference between leakage and training-serving skew?

**Go deeper:** [Eval plan template](../../problem-to-production/templates/eval-plan.md)

### ML-03: The feature computed two ways
**Role:** Architect · **Level:** Senior (6 to 8 years) · **Time:** 15 minutes

> **Scenario:** A recommendation model uses "customer's average order value in the last 30 days". In
> training it was computed in a nightly SQL job; in production, a Java service computes it at request
> time. Results in production are worse than in tests, and the two teams blame each other. Design a fix.

**What the interviewer is testing:** training-serving skew and the platform patterns that prevent it.

**Model answer**

1. **Confirm the skew.** Log the online feature values with each prediction and compare with the
   offline job for the same customers and times. Differences usually come from time windows (calendar
   versus rolling days), time zones, currency handling, refunds included or not, and missing values.
2. **One definition, two serving paths.** Use a **feature store** or a shared feature library: the
   feature is defined once and materialised to an offline store (for training, with point-in-time
   correctness) and an online store (for low-latency serving).
3. **Train on logged features.** Where possible, train on the feature values that were actually served,
   logged at prediction time.
4. **Monitor.** Compare the distribution of each feature online versus training; alert on divergence.
5. **Ownership.** One team owns each feature's definition and tests; consumers do not re-implement it.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Logs online values and compares them with offline values | Argues about whose code is right |
| Defines features once with a feature store or shared library | Keeps two implementations "in sync" by hand |
| Ensures point-in-time correctness | Joins on latest values |
| Monitors feature distributions in production | Monitors only model accuracy |

**Follow-ups**

- How does the same problem appear in RAG (embedding at index time versus query time)?
- What latency does the online store need?
- When is a feature store too much for a small team?

**Go deeper:** [Data stores](../../00-reference-architecture/02-component-lld.md#17-data-stores)

### ML-04: The churn model after a price change
**Role:** Architect, FDE · **Level:** Core (4 to 6 years) · **Time:** 10 minutes

> **Scenario:** A telecom company changed its prices in March. The churn model trained in January now
> flags the wrong customers, and the retention team's offers are wasted. How do you detect this kind of
> problem early and decide when to retrain?

**What the interviewer is testing:** data drift versus concept drift, monitoring and retraining
policy.

**Model answer**

1. **Name the drift.** **Data drift:** the input distribution changes (new plans, new prices).
   **Concept drift:** the relationship between inputs and churn changes (price-sensitive customers now
   behave differently). A price change can cause both.
2. **Monitor inputs.** Track feature distributions against the training set with a statistic such as
   the population stability index or a KS test, and alert when key features move.
3. **Monitor outcomes.** Churn labels arrive late (a month or more). Track early proxies (contract
   downgrades, complaints) and the model's calibration as labels arrive.
4. **Retraining policy.** Retrain on a schedule *and* on triggers (drift alerts, known business events
   such as price changes). Validate the new model on the most recent period before swapping it in.
5. **Involve the business.** Known changes (pricing, campaigns) should trigger a model review in
   advance, not after the damage.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Separates data drift from concept drift | "Retrain every week" with no monitoring |
| Monitors inputs, outputs and delayed labels | Waits for the retention team to complain |
| Retrains on schedule and on triggers, with validation | Retrains automatically and deploys without checks |
| Links model reviews to business events | Treats the model as separate from the business |

**Follow-ups**

- How do you measure the value of the retention offers, not just the model?
- What does drift look like for an LLM assistant?
- How would you set the PSI alert threshold?

**Go deeper:** [OB-02: it got worse and nobody changed anything](06-observability-and-incidents.md#ob-02-it-got-worse-and-nobody-changed-anything)

### ML-05: LLM or a classic classifier for ticket routing?
**Role:** Architect, FDE · **Level:** Core (4 to 6 years) · **Time:** 10 minutes

> **Scenario:** A service desk receives 50,000 tickets a day and routes them to 40 queues. They have two
> years of tickets with the queue that finally resolved each one. A vendor proposes an LLM for routing.
> What do you recommend?

**What the interviewer is testing:** choosing the right model type on cost, latency, data and
accuracy, without hype in either direction.

**Model answer**

1. **They have lots of labels.** Two years of routed tickets is a strong training set. A classic text
   classifier (for example a fine-tuned small transformer, or even a linear model on embeddings) is
   cheap, fast, and easy to retrain and calibrate.
2. **Where an LLM helps:** new or rare queues with few examples, tickets in many languages, extracting
   fields, and explaining a routing decision. A zero-shot LLM also gives a quick baseline before
   training anything.
3. **A practical design:** the classifier routes confident cases; low-confidence tickets go to an LLM
   with the queue descriptions, or to a person. Use the LLM to clean noisy labels (tickets that were
   re-routed several times).
4. **Compare on the same test set:** accuracy per queue, cost per 1,000 tickets, latency, and how each
   handles a new queue being added.
5. **Watch the labels.** The "final queue" may not be the *right* first queue; sample and check.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Uses the existing labels to train a cheap classifier | Uses an LLM for everything because it is new |
| Uses the LLM for the cases classifiers handle badly | Dismisses LLMs entirely |
| Combines them by confidence | Picks one |
| Compares cost and accuracy on the same test set | Compares demos |

**Follow-ups**

- What is calibration and why does the confidence threshold depend on it?
- 50,000 tickets a day: estimate the daily cost of LLM routing with a small model.
- How do you add a new queue next month?

**Go deeper:** [From LLM to graph](../../llm-to-graph/lesson.md#4-the-tradeoffs-side-by-side)

### ML-06: Fine-tuning a small model
**Role:** Architect · **Level:** Senior (6 to 8 years) · **Time:** 15 minutes

> **Scenario:** A large model extracts fields from insurance forms well but costs too much at 3 million
> forms a month. You want to fine-tune a small open-weight model to do the same job. Plan it.

**What the interviewer is testing:** practical fine-tuning: data, method, evaluation and operations.

**Model answer**

1. **Define the task tightly:** a fixed JSON schema with field types, and a validator in code.
2. **Data.** Use the large model to label a large set of real forms (distillation), then have people
   correct a sample, and keep a separate human-labelled test set that the training never sees. Cover
   all form types and the rare layouts.
3. **Method.** Parameter-efficient fine-tuning such as **LoRA** (or QLoRA on a quantised base) trains
   small adapter weights; it is cheaper and lets you keep several adapters on one base model.
4. **Evaluate per field:** exact match and field-level precision and recall, schema validity, and
   performance on rare form types. Compare with the large model and check for regressions on general
   instructions the small model still needs.
5. **Serve and route.** Run the small model for most forms; send low-confidence or invalid outputs to
   the large model (a cascade). Track the fallback rate.
6. **Operate.** Version datasets and adapters, retrain when new form layouts appear, and re-check the
   licence of the base model for commercial use.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Distils from the large model with human-checked labels | Trains on unchecked model outputs only |
| Keeps a human-labelled held-out test set | Tests on the training distribution |
| Uses LoRA or QLoRA and explains why | "Retrain the whole model" |
| Cascades to the large model on low confidence | Replaces the large model completely |

**Follow-ups**

- How many examples do you need, and how would you find out?
- What is catastrophic forgetting and does it matter here?
- How do you compute the break-even point against the API?

**Go deeper:** [Model supply](../../problem-to-production/deep-dives/model-supply.md#2-choosing-an-open-weight-model) ·
[Model card template](../../problem-to-production/templates/model-card.md)

### ML-07: Choosing and changing an embedding model
**Role:** Architect · **Level:** Senior (6 to 8 years) · **Time:** 15 minutes

> **Scenario:** Your RAG system uses an embedding model chosen two years ago. A newer model scores
> higher on a public leaderboard. Re-embedding 80 million chunks will take days and cost money. Should
> you switch, and how?

**What the interviewer is testing:** evaluating embeddings on your own data and migrating an index
safely.

**Model answer**

1. **Evaluate on your data.** Leaderboards average many tasks and languages that may not match yours.
   Use your labelled retrieval set (queries with the right chunks) and compare recall@k and MRR, by
   language and domain.
2. **Consider the whole cost:** vector dimension (storage and memory), query latency, hosting or API
   cost per million tokens, the licence, and whether it handles your languages and jargon.
3. **Consider cheaper wins first:** hybrid search, a reranker, better chunking. Often they beat a model
   swap.
4. **Migrate safely.** Vectors from different models are not comparable, so you cannot mix them in one
   index. Build a new index in parallel (embed changed documents into both during the migration),
   compare the two on live queries in shadow, then switch the alias and keep the old index for
   rollback.
5. **Record versions:** store the embedding model ID with every vector.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Evaluates on its own retrieval set | Trusts the leaderboard |
| Counts storage, latency and licence | Looks only at quality |
| Tries rerankers and hybrid search first | Re-embeds at the first sign of trouble |
| Builds a parallel index with shadow testing and rollback | Re-embeds in place |

**Follow-ups**

- How do you cut storage cost for 80 million vectors?
- What is Matryoshka-style dimension truncation, and when is it useful?
- How do you keep the index consistent while documents keep changing during the migration?

**Go deeper:** [RAG service and ingestion](../../00-reference-architecture/02-component-lld.md#11-rag-service-and-ingestion)

### ML-08: Is the 2% uplift real?
**Role:** Architect, FDE · **Level:** Core (4 to 6 years) · **Time:** 10 minutes

> **Scenario:** An A/B test of a new product-recommendation model shows a 2% increase in click-through
> after three days. The product manager wants to roll it out today. What do you check?

**What the interviewer is testing:** experiment hygiene: significance, power, sample ratio,
novelty and guardrail metrics.

**Model answer**

1. **Was the test designed?** A primary metric, a minimum detectable effect and a sample size agreed
   before starting. Stopping early when the result looks good inflates false positives.
2. **Is it significant?** Confidence interval for the difference, not only a p-value. Three days may not
   cover weekly patterns; run at least one full week, often two.
3. **Sample ratio mismatch.** If the split was 50/50 but the groups are 52/48, assignment or logging is
   broken and the result cannot be trusted.
4. **Novelty effect.** New recommendations get curiosity clicks that fade.
5. **Is clicking the goal?** Check guardrail and downstream metrics: purchases, revenue per visitor,
   returns, page latency.
6. **Segments.** Look at new versus returning users and mobile versus desktop, but treat segment
   findings as hypotheses, not conclusions.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Checks pre-registration, power and duration | Ships because the number went up |
| Checks sample ratio mismatch | Trusts the assignment |
| Considers novelty and weekly cycles | Uses three days of data |
| Looks at purchases and guardrail metrics | Optimises clicks alone |

**Follow-ups**

- How would you A/B test an LLM assistant where each conversation is long and different?
- What is a minimum detectable effect, and how does it set the sample size?
- When would you use an interleaving test instead?

**Go deeper:** [EV-06: offline scores go up, customers are less happy](03-evaluation-and-quality.md#ev-06-offline-scores-go-up-customers-are-less-happy)

### ML-09: Why was my loan declined?
**Role:** Architect · **Level:** Senior (6 to 8 years) · **Time:** 15 minutes

> **Scenario:** A lender uses a gradient-boosted model to decline or approve small loans, and wants an
> LLM assistant to explain decisions to customers. The regulator expects specific, accurate reasons.
> Design the explanation path.

**What the interviewer is testing:** explainability that is faithful to the model, and keeping the LLM
from inventing reasons.

**Model answer**

1. **Reasons come from the model, not the LLM.** Compute feature contributions for each decision (for
   example SHAP values for tree models) and map the top negative contributors to approved **reason
   codes** ("high existing debt compared with income").
2. **Make the model explainable by design** where possible: monotonic constraints (more income never
   lowers the score), excluded protected attributes, and fairness tests for proxies.
3. **The LLM only phrases.** It receives the reason codes and approved wording, and turns them into a
   clear, polite letter or chat answer. It cannot add reasons. A check confirms every reason in the text
   maps to a code.
4. **Actionable and honest.** Where allowed, include what would change the outcome. Never say the
   decision was made by a person if it was not.
5. **Audit.** Log the model version, inputs, contributions, reason codes and the final text for every
   decision.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Derives reasons from model contributions and reason codes | Asks the LLM to explain why the model declined |
| Constrains the model for explainability and fairness | Treats the model as a black box |
| Lets the LLM phrase approved reasons only, with a check | Free-text explanations |
| Logs everything for audit | No record of the reasons given |

**Follow-ups**

- SHAP values can be unstable for correlated features. What do you do?
- How do you test that the explanations are understandable?
- What changes if the decision model itself becomes an LLM?

**Go deeper:** [Banking security and guardrails](../../02-banking/security-guardrails.md)

### ML-10: Five hundred labels and a deadline
**Role:** FDE · **Level:** Core (4 to 6 years) · **Time:** 10 minutes

> **Scenario:** A client wants to classify supplier contracts into 12 risk categories. They have only
> 500 labelled contracts, some categories have fewer than 15 examples, and they need a working system in
> three weeks. What do you do?

**What the interviewer is testing:** working with little data: baselines, LLMs for labelling, active
learning and honest evaluation.

**Model answer**

1. **Baseline fast with an LLM.** A well-written prompt with the category definitions and a few
   examples gives a zero- or few-shot classifier in days. Measure it on a held-out part of the 500.
2. **Evaluate honestly with small data.** Use stratified cross-validation; report per-category results
   with their uncertainty, because 15 examples cannot prove much.
3. **Grow the labels efficiently.** Use the LLM to pre-label unlabelled contracts, and have the client's
   experts correct them, prioritising the uncertain cases (active learning). Experts correct faster than
   they label from scratch.
4. **Decide the long-term model later.** With a few thousand corrected labels, a fine-tuned small model
   may be cheaper and more stable; until then, the LLM classifier with human review on low confidence is
   fine.
5. **Be clear with the client** about which categories are reliable now and which need more data.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Builds an LLM baseline in days and measures it | Trains a deep model on 500 examples |
| Uses cross-validation and reports uncertainty per class | One accuracy number on a tiny test set |
| Uses pre-labelling and active learning with experts | Asks experts to label thousands from scratch |
| Tells the client which categories are reliable | Promises equal accuracy everywhere |

**Follow-ups**

- How do you handle a contract that fits two categories?
- The experts disagree on 20% of labels. What does that mean for your target?
- How would you keep personal data in the contracts safe when using a hosted model?

**Go deeper:** [EV-03: a new client with no test data](03-evaluation-and-quality.md#ev-03-a-new-client-with-no-test-data)
