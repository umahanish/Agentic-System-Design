# Stage 2 lab: build one workflow (75 minutes)

The roadmap's milestone for this stage is simple: **build one workflow that works**. These exercises get you there in small steps. Exercises 1 to 3 need only Python; 4 and 5 need n8n; 6 needs Power Automate.

```bash
cd beyond-prompt-engineering/code
python stage2_workflow.py --mock
python -m unittest discover -s tests     # 20 tests, all should pass before you start
```

## Exercise 1: fix a wrong draft reply (15 minutes)

Ticket T-1005 asks for a new laptop. The workflow drafts a self-service reply, but the draft is about *returning* old laptops, which does not answer the question.

1. Run `python stage2_workflow.py --mock` and read the T-1005 draft.
2. Find out why retrieval picked that line. Hint: in a Python shell, run `kb.index().search(text, k=3)` with the ticket's subject and body and look at the scores.
3. Fix it without hard-coding T-1005.

**Done when:** the T-1005 draft quotes the replacement rule ("Standard laptops are replaced every 4 years...") and the tests still pass.

## Exercise 2: a new category (10 minutes)

Printers are not a category yet. A ticket saying "The 3rd floor printer shows error 49.4C02" lands in "other".

1. Add a printer rule to `classify_rules()` in `bpe/triage.py` that maps it to `hardware`, `P4`.
2. Add the same rule to the **Classify with rules** JavaScript in `tools/gen_n8n_workflows.py` and regenerate the workflow files with `python tools/gen_n8n_workflows.py` (from the repository root).
3. Run the tests. The parity test fails if Python and JavaScript disagree.

**Done when:** both versions classify the printer ticket the same way and all tests pass.

## Exercise 3: make it idempotent (10 minutes)

If the ITSM tool retries a webhook, the same P1 ticket could page on-call twice.

Write a small wrapper around `triage()` that remembers ticket IDs it has already routed (a Python set is fine for the lab) and returns `route: "duplicate_ignored"` for a repeat.

**Discuss:** where would this state live in production, and for how long?

## Exercise 4: run the workflow in n8n (15 minutes)

1. Import `n8n/it-ticket-triage-rules.json` and publish it (older versions: set it to Active).
2. Post all eight tickets: `python stage2_workflow.py --send http://localhost:5678/webhook/ticket-triage`.
3. Open **Executions** and find T-1007. Confirm the card number never appears after the **Redact PII** node.

**Done when:** you have eight successful executions and a screenshot of T-1007's redacted text.

## Exercise 5: add a real action in n8n (10 minutes)

Replace **Notify SOC (stub)** with a real notification your class can see: a Microsoft Teams or Slack message node, or an email node pointed at your own address. Keep the redacted text in the message, never the original.

**Done when:** posting T-1004 produces a message you can show.

## Exercise 6: build it in Power Automate (15 minutes)

Follow part C of the [demo session](demo-session.md): manual trigger, **Run a prompt**, **Parse JSON**, then a **Switch** on priority. Test with T-1002 and T-1004.

**Done when:** the flow's run history shows a P1 route for T-1002 and a security route for T-1004.

---

## Solutions

<details>
<summary>Exercise 1</summary>

The scores show that words like "new", "old", "please" and "one" carry no meaning here but still match the returns rule ("Old laptops must be returned... the new one"). Add them to `STOPWORDS` in `bpe/kb.py`:

```python
STOPWORDS = set(
    "a an and are as at be by can do does for from how i in is it my of on or the to what when where which who "
    "with you your we our this that should must get new old please one month minute".split()
)
```

The top hit becomes "Standard laptops are replaced every 4 years. Engineering laptops are replaced every 3 years. [laptop-refresh.md]" and all 20 tests still pass.

Other good answers: search with the classifier's one-line `summary` instead of the raw ticket, or show the top three hits to the reviewer. The teaching point: a draft that sounds fine can still be wrong, which is exactly why `needs_human_review` is `true`.
</details>

<details>
<summary>Exercise 2</summary>

Python, before the laptop rule:

```python
if any(w in t for w in ["printer", "toner", "print queue"]):
    return {"category": "hardware", "priority": "P4", "reason": "printer problem"}
```

JavaScript, in the same position in `CLASSIFY_JS`:

```javascript
if (has(['printer', 'toner', 'print queue'])) return { category: 'hardware', priority: 'P4', reason: 'printer problem' };
```

Order matters in both: rules are checked top to bottom, so put it where the two versions match.
</details>

<details>
<summary>Exercise 3</summary>

```python
_seen: set[str] = set()

def triage_once(ticket, **kw):
    if ticket["id"] in _seen:
        return {"id": ticket["id"], "route": "duplicate_ignored"}
    _seen.add(ticket["id"])
    return triage(ticket, **kw)
```

In production the key goes in a shared store with an expiry (Redis, a database table, or n8n's data tables), because several workflow workers may run at once. Keep it at least as long as the caller's retry window.
</details>

<details>
<summary>Exercise 4</summary>

Expected routes: T-1002 is paged to on-call, T-1004 and T-1007 go to the SOC, and the other five are queued. In T-1007, the **Redact PII** output shows `<CARD_1>` where the card number was, and `pii_found` is `["CARD"]`. The course tests prove the same result offline by running the workflow's JavaScript in Node.
</details>

<details>
<summary>Exercise 5</summary>

Any messaging node works. Use an expression such as `{{ $json.id }} {{ $json.priority }}: {{ $json.redacted_text }}` for the message text. Using `redacted_text` keeps personal data out of the chat channel, which is itself a system that keeps logs.
</details>

<details>
<summary>Exercise 6</summary>

Generate the Parse JSON schema from a sample reply such as `{"category":"security","priority":"P2","summary":"Phishing link clicked","reason":"phishing"}`. If Parse JSON fails, the prompt probably returned extra text around the JSON: tighten the instruction ("Reply with the JSON object only") and test again in the prompt editor. That failure is the Power Automate version of rule 1 in the lesson: structured output from every AI step.
</details>
