# Stage 1 lab: engineer the context (75 minutes)

Work in pairs. Everything runs offline with `--mock`. If you have an API key, repeat any exercise without `--mock` and compare.

```bash
cd beyond-prompt-engineering/code
python stage1_context.py --mock --demo
```

## Exercise 1: add knowledge (15 minutes)

Orbit Systems has a printing policy that the assistant does not know yet.

1. Create `data/kb/printing.md` with a title line, an owner line and three bullet rules. Include one rule about printer error `49.4C02`.
2. Ask: `python stage1_context.py --mock --ask "My printer shows error 49.4C02. What do I do?"`
3. Check that the answer cites `[printing.md]`.

**Done when:** the answer gives your fix and cites your file, and you changed no Python code.

## Exercise 2: remove a rule and watch it fail (10 minutes)

1. Open `bpe/context.py` and find `SYSTEM_RULES`. Write down what rule 1 does.
2. In a Python shell, call `assemble()` with `instructions="You are the IT service desk assistant for Orbit Systems."` and ask "What is the cafeteria menu today?" (see the solution for the snippet).
3. Compare with the normal rules.

**Discuss:** which line of the instructions prevented the made-up menu? How would you prove it keeps working after someone edits the prompt next month? (Stage 4 answers this.)

## Exercise 3: find the budget cliff (15 minutes)

Run the VPN 809 question with budgets of 400, 300, 250, 200 and 150 tokens. For each, record the total tokens, what was dropped and whether the answer still says "SSL fallback".

**Done when:** you can name the smallest budget that still answers correctly, and explain why the answer at 150 tokens is still *safe* even though it is not useful.

## Exercise 4: teach the memory a new fact (15 minutes)

1. Add a rule to `FACT_RULES` in `bpe/context.py` that captures "I'm on the engineering team" as `team = engineering`.
2. Run `python stage1_context.py --mock --chat --show-context`, type "Hi, I'm on the engineering team.", then "How often is my laptop replaced?".
3. Find `<user_facts>` in the printed context.

**Done when:** the fact appears in the context and the answer gives the engineering rule (3 years).

## Exercise 5: the same knowledge in Gemini Notebook (15 minutes)

1. Create a notebook and add the files from `data/kb/` (including your `printing.md`).
2. Ask the questions from exercises 1 to 4 and record the answers and citations in a table.
3. Ask one question your files cannot answer.

**Discuss:** what can you control in code that you cannot control in the notebook, and the other way round?

## Stretch: hybrid retrieval (homework)

BM25 misses synonyms ("can't sign in" vs "locked"). Sketch how you would add embeddings and combine the two rankings. Which part of `kb.search()` changes and which parts of `assemble()` stay the same?

---

## Solutions

<details>
<summary>Exercise 1</summary>

```markdown
# Printing (policy IT-OPS-040)

Owner: End-user computing. Last reviewed: 2026-11-01.

- Printer error 49.4C02 is a firmware fault. Switch the printer off for 30 seconds, then on again. If it returns, raise a P4 ticket for End-user computing.
- Colour printing is limited to 200 pages per person per month.
- Print jobs left uncollected for 24 hours are deleted from the secure print queue.
```

Expected answer: "Printer error 49.4C02 is a firmware fault. Switch the printer off for 30 seconds, then on again. If it returns, raise a P4 ticket for End-user computing. [printing.md]"

Teaching point: knowledge changed without a code change or retraining. That is why facts belong in context.
</details>

<details>
<summary>Exercise 2</summary>

```python
from bpe.context import assemble
from bpe.llm import MockLLM, text_of

ctx = assemble("What is the cafeteria menu today?",
               instructions="You are the IT service desk assistant for Orbit Systems.")
print(text_of(MockLLM().create(system=ctx.system, messages=[{"role": "user", "content": ctx.user}])))
# -> Today's menu is pasta, a green salad and tomato soup.   (made up)
```

With the normal `SYSTEM_RULES` the answer is "I don't know based on the documents I was given." Rule 1 ("answer only from the documents... say I don't know") is what stops it. The proof that it keeps working is a test: golden question Q9 in stage 4 fails if the answer does not contain "don't know".
</details>

<details>
<summary>Exercise 3</summary>

Measured with the mock (token counts are estimates at about 4 characters per token):

| Budget | Total tokens | Dropped | Says "SSL fallback" |
|---|---|---|---|
| 400 | 326 | nothing | yes |
| 300 | 284 | doc #4 | yes |
| 250 | 240 | docs #4 and #3 | yes |
| 200 | 190 | docs #4, #3 and #2 | yes |
| 150 | 130 | all four documents | no: "I don't know" |

The smallest working budget is about 200 tokens, because the best-ranked document survives longest. At 150 tokens only the instructions and the question fit (and they already exceed the budget, so nothing more can be dropped). The answer is "I don't know", which is unhelpful but safe: the grounding rule still holds when the knowledge is missing.
</details>

<details>
<summary>Exercise 4</summary>

```python
FACT_RULES.append(
    ("team", re.compile(r"\bI(?:'m| am) on the (\w+) team\b", re.I), "{0}")
)
```

The context now contains:

```text
<user_facts>
- team: engineering
</user_facts>
```

and the answer is "Standard laptops are replaced every 4 years. Engineering laptops are replaced every 3 years. [laptop-refresh.md]". Without the fact, the mock also adds the unrelated early-replacement rule. The fact is added to the retrieval query too, which is why the engineering line ranks first.
</details>

<details>
<summary>Exercise 5</summary>

Expect the notebook to answer exercises 1 to 4 correctly with clickable citations, and to say the sources do not cover the off-topic question. In code you control the chunk size, the ranking, the token budget, the exact rules and the tests; in the notebook you get a polished interface, many file types, reports, mind maps and audio overviews with no code. Many teams use a notebook to prototype the knowledge set and code to ship it.
</details>

<details>
<summary>Stretch</summary>

Only `kb.search()` changes: compute an embedding per chunk once, embed the query, take the top results by cosine similarity, and merge them with the BM25 list (for example with reciprocal rank fusion). `assemble()` still receives a ranked list of chunks, so priorities, the budget, the source tags and the rules stay exactly the same. That separation is the design lesson.
</details>
