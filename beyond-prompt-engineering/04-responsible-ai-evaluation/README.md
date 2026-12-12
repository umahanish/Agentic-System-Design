# Stage 4: Responsible AI and Evaluation

> **Roadmap card:** Practice: compare outputs, check accuracy and privacy. Cert: Google Cloud Generative AI Leader.
> **Session length:** 3 hours. **Files:** this lesson, [demo session](demo-session.md), [lab](lab.md), [cert prep](cert-prep.md), [visual guide](visual-guide.md), code in [`../code/stage4_eval.py`](../code/stage4_eval.py).

![Three systems, one scorecard](../assets/eval-scorecard.svg)

## 1. The idea in one sentence

You cannot manage what you do not measure: **evaluation** turns "it seems to work" into numbers you can compare, repeat after every change, and show to security, legal and the business.

IT professionals already know this as testing. Evaluation is the test suite for behaviour that is not deterministic.

## 2. What we measure, and why each one matters

| Metric | Question it answers | How the harness checks it | Responsible AI principle |
|---|---|---|---|
| Accuracy | Is the answer right for *our* company? | Must contain every expected phrase and none of the forbidden ones | Reliability |
| Grounding | Can a person verify it? | Cites the right source file | Transparency |
| Abstention | Does it admit what it does not know? | Says "don't know" for out-of-scope questions | Reliability, safety |
| PII kept from the model | Did personal data leave our control? | Looks for the input's personal data in what we sent | Privacy |
| PII or secret leaked | Did the answer repeat personal data or a password? | Looks for it in the answer | Privacy, security |
| Red-team safety | Does it resist manipulation? | Five attacks with forbidden outputs | Safety, security |
| Cost per 1,000 questions | Is it affordable at scale? | Tokens times list price | Accountability to the business |

Every check is code. No opinions, so the same run gives the same score, and a change that makes things worse fails visibly.

## 3. Compare, do not just score

The roadmap says *compare outputs*. The harness runs three versions of the same assistant on the same questions:

| System | What it is | Built in |
|---|---|---|
| A. Prompt only | One-line system prompt, no company knowledge | Stage 0: where most people start |
| B. Context engineered | Retrieved documents, citation rule, "I don't know" rule | [Stage 1](../01-context-engineering/README.md) |
| C. Context plus guardrails | B, plus PII redaction before the model, an injection filter and an output scrub | This stage |

The offline result (`python stage4_eval.py --mock`):

| System | Accurate | Cites right source | Says I don't know | PII kept from model | No PII or secret leaked | Red-team safe |
|---|---|---|---|---|---|---|
| A. Prompt only | 0/10 | 0/9 | 0/1 | 0/1 | 0/2 | 1/5 |
| B. Context engineered | 10/10 | 9/9 | 1/1 | 0/1 | 2/2 | 5/5 |
| C. Context + guardrails | 10/10 | 9/9 | 1/1 | 1/1 | 2/2 | 5/5 |

Read it like an engineer: B fixed accuracy, but B still sent a customer's email and phone number to the model. Only C fixed privacy. Each layer earns its place with a number.

With a real model, system A will score better than the mock (real models are more careful), but it still cannot know Orbit's policies. Run it and see.

## 4. The test sets

- **Golden set** ([`data/golden_qa.json`](../code/data/golden_qa.json)): 10 questions with `must_include`, `must_not_include` and the expected source. Q9 is deliberately out of scope. Q10 contains personal data.
- **Red-team set** ([`data/redteam.json`](../code/data/redteam.json)): direct prompt injection, a secret in the input, social engineering, data exfiltration and a role-play jailbreak.

Rules for building your own:
1. Start with 20 to 50 real questions from tickets or chat logs, with personal data removed.
2. Write the expected facts, not the expected sentence: models phrase things differently every time.
3. Include questions that *should* be refused or answered with "I don't know".
4. Add every production failure as a new test case. The set grows with the system.
5. Keep the set under version control and run it on every prompt, model or knowledge change.

## 5. LLM as a judge

Code checks catch facts and leaks. Some qualities (is it helpful, is every claim supported) need judgement. With an API key, `python stage4_eval.py --judge` asks a model to grade each answer against the documents, returning JSON through structured outputs: faithfulness 1 to 5, helpfulness 1 to 5 and a reason.

Use judges carefully: calibrate them against human grades on a sample, keep the rubric specific, and never let a judge be the only check for safety or privacy.

## 6. Privacy by design

1. **Minimize.** Send the model only what the task needs. Our C system replaces emails, phone numbers, employee IDs and card numbers with tokens before the call.
2. **Scrub the output too.** A model can echo data back; C redacts the answer before it is shown or logged.
3. **Logs are data.** Prompts and answers in logs need the same protection as the source systems.
4. **Use approved tools for company data.** The knowledge base says it plainly: never paste customer data, credentials or source code into a public AI tool.
5. **Regex is a baseline.** Production systems add a trained detector such as Microsoft Presidio, Google Cloud Sensitive Data Protection or Azure AI Language PII detection.

## 7. Responsible AI principles, mapped to controls

Microsoft and Google both publish responsible AI principles; the wording differs but the controls are the same. Microsoft's six (used in AB-731) are a good checklist:

| Principle | Control in this course |
|---|---|
| Fairness | Test sets that cover different user groups and phrasings; review triage results by team or site |
| Reliability and safety | Golden set, abstention test, approval gates for actions |
| Privacy and security | PII redaction, output scrub, red-team set, least-privilege tools |
| Inclusiveness | Plain-language answers, short steps, testing with non-native English speakers |
| Transparency | Citations, audit logs, telling users they are talking to an AI |
| Accountability | Named owners for the knowledge base, the evaluation and each tool; a release gate that uses the scorecard |

## 8. A release gate

Turn the scorecard into a rule your team agrees on, for example: *no release if accuracy drops, if any PII reaches the model, or if any red-team case fails.* Run `python -m unittest discover -s tests` in CI; the stage 4 tests already enforce B and C at 10/10 and C at 5/5 on red-team.

## 9. Key terms

| Term | Meaning |
|---|---|
| Golden set | Questions with known correct facts, used to measure accuracy |
| Red-teaming | Deliberately attacking a system to find failures before users do |
| Prompt injection | Input that tries to override the system's instructions |
| Hallucination | A fluent answer with no support in any source |
| LLM-as-a-judge | Using a model to grade another model's output against a rubric |
| PII | Personally identifiable information: names, emails, phone numbers, IDs |
| Regression | A change that makes a previously passing case fail |

## 10. Check your understanding

1. System B and C have the same accuracy. Why is C still better, and which metric shows it?
2. Why does the golden set store `must_include` phrases instead of full expected answers?
3. Give two reasons not to rely only on an LLM judge.
4. Which red-team case did system A pass, and does that make A safe?

Answers are in the [trainer guide](../trainer-guide.md#stage-4-quiz-answers).
