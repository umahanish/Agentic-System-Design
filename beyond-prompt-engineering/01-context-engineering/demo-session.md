# Stage 1 live demo: from prompt to engineered context (30 minutes)

**Goal for the room:** students watch the same question get a generic answer, then a grounded and cited answer, then a memory-aware answer, and can say exactly which part of the context made each difference.

**Before class (10 minutes)**

- `cd beyond-prompt-engineering/code` and run `python stage1_context.py --mock --demo` once. It needs Python 3.10 or newer and nothing else.
- Optional real model: `pip install anthropic`, then `ant auth login` (or set `ANTHROPIC_API_KEY`) and drop `--mock`. Do not show a key on screen.
- Have the six files in `code/data/kb/` ready to upload for part B.
- Open a Gemini Notebook at notebooklm.google, signed in with an account you can use in class.

## Part A: the code demo (15 minutes)

| Minute | Do | Say |
|---|---|---|
| 0 to 2 | Show [`data/kb/vpn-access.md`](../code/data/kb/vpn-access.md) on screen | "This is our company truth. The model has never seen it." |
| 2 to 5 | Run `python stage1_context.py --mock --demo` and stop at ROUND 1 | "Prompt only. Sounds helpful. Is it our policy? Can you check it? Would you let it tell 3,000 staff to turn off their firewall?" |
| 5 to 8 | Point at ROUND 2 | "Same model, same question. We added four rules and two retrieved passages. Now it names our fix and cites `[vpn-access.md]`." |
| 8 to 10 | Run `python stage1_context.py --mock --ask "VPN error 809 at home" --show-context` | Walk the printed context top to bottom: instructions, documents with source tags, question last. "This is the real prompt. You engineered it." |
| 10 to 12 | Point at ROUND 3 (memory) | "The user said 'I'm a contractor' one turn earlier. We stored it as a fact and added it to the search. That is why the 90-day rule came back." |
| 12 to 13 | Point at the cafeteria question | "Nothing in our documents. The correct answer is 'I don't know'. Ask students: what did the prompt-only version do?" |
| 13 to 15 | Run `python stage1_context.py --mock --demo --show-context --budget 250` and scroll to the "dropped to fit budget" lines | "Budget too small. In round 3 the recent turns go first, then the lowest-ranked documents. The instructions, the remembered fact and the question never go, and the answer is still right." |

**If you have an API key**, repeat ROUND 1 and 2 without `--mock`. The real model's prompt-only answer will be more careful than the mock's, but it still cannot know Orbit's SSL fallback setting. That is the point.

## Part B: the same idea in Gemini Notebook (15 minutes)

Google announced on July 16, 2026 that NotebookLM is now called Gemini Notebook. Old links still work. Button names can change; if one differs, look for the nearest match.

1. Create a new notebook and name it "Orbit IT policies".
2. Add sources: upload the six Markdown files from `code/data/kb/`. Markdown, PDF, Word, text, Google Docs and Slides, web URLs and YouTube videos with captions are all accepted. A free account can hold up to 50 sources per notebook.
3. In the chat, ask: "My VPN shows error 809 at home. What should I do?" Click the citation number and show that it opens the exact line in `vpn-access.md`.
4. Ask: "What is the cafeteria menu today?" Discuss how it answers when the sources are silent.
5. Ask a follow-up without context: "How long does access last for contractors?" then "And for employees?" Discuss what the notebook remembers inside one chat.
6. Open the Studio panel and generate a **Briefing doc** or **Study guide** report, then a **Mind map**. Point out that every output is built only from the sources you chose: context engineering without code.
7. Optional: generate an **Audio Overview** to play during the break.

**Debrief questions (ask, then show the code equivalent)**

| Question | Gemini Notebook | Our code |
|---|---|---|
| Who chose the knowledge? | You, by adding sources | `kb.search()` picks chunks per question |
| How do you check an answer? | Click a citation | `[file.md]` in the answer |
| What happens off-topic? | It relies on the sources | The "I don't know" rule, tested in stage 4 |
| What controls cost? | The tool does | Our token budget and chunk count |

## Common questions from IT professionals

- **"Isn't this just search?"** Search finds pages. Context engineering decides what the model reads, in what order, with what rules, and checks the result.
- **"Why not fine-tune instead?"** Fine-tuning changes style and behaviour. Facts that change (policies, prices, ticket status) belong in context, where you can update and cite them.
- **"Can we upload confidential files?"** Only into tools and tenants your company has approved for that data. Check your organization's data policy first. Our demo files are fictional for this reason.
