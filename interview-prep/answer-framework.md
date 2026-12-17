# The answer framework: six steps for any scenario question

Interviewers at 4 to 8 years are not checking whether you know a term. They are checking whether you
can take a vague situation and reason your way to a safe, measurable design, out loud, while they
interrupt you. The same six steps work for a 5-minute scenario and a 45-minute whiteboard round.

![Six steps: clarify, quantify, sketch, go deep, break it, measure](assets/answer-framework.svg)

| Step | What you do | Time in a 45-minute round | Time in a 10-minute scenario |
|---|---|---|---|
| **1. Clarify** | Ask 3 to 5 questions that change the design: users, scope, actions, data, rules, success | 5 minutes | 1 minute |
| **2. Quantify** | Turn words into numbers: requests per second, tokens, cost, latency, accuracy targets | 3 minutes | 30 seconds |
| **3. Sketch** | Draw the main boxes and the path of one request. Name what is code and what is the model | 5 minutes | 1 minute |
| **4. Go deep** | Pick the two or three hardest parts and design them properly: identity, tools, retrieval, evals | 20 minutes | 4 minutes |
| **5. Break it** | Say how it fails (outage, injection, wrong answer, cost spike) and what limits the damage | 7 minutes | 2 minutes |
| **6. Measure** | Say how you will know it works, how you release changes safely, and the trade-offs you made | 5 minutes | 1 minute |

## Step by step

1. **Clarify.** Good questions change the design: "Can the agent take actions or only answer?",
   "What happens today when a person does this?", "Which regulations apply?". Bad questions only delay:
   "Which cloud do you use?" when it changes nothing. If the interviewer says "you decide", state your
   assumption and move on.
2. **Quantify.** Do the arithmetic aloud and round it. Requests a day / 86,400 = average per second;
   multiply by 3 to 6 for the peak. Concurrency = arrival rate x time per request (Little's law). Tokens x
   price = cost. See [numbers to know](numbers-to-know.md).
3. **Sketch.** Start with the user and the systems of record. Draw the gateway, the guardrails, the
   orchestrator, the model gateway, the tool gateway, retrieval, human hand-over and observability only
   if they are needed. Say which steps are deterministic code.
4. **Go deep.** Choose the parts where this system is different from a generic chatbot. For an agent
   that acts, that is identity and tool safety. For a knowledge assistant, it is retrieval quality and
   permissions. Name the trade-off for every choice.
5. **Break it.** Walk through the failures in this order: dependency down, model slow or wrong, attack
   (prompt injection, data exfiltration), cost runaway, and human failure (people approving without
   reading). For each one say what limits the damage.
6. **Measure.** Offline evals that gate releases, online metrics tied to the business (not only
   accuracy), SLOs with alerts, and a canary for every prompt or model change.

## When the question is about something you have not heard of

Interviewers increasingly ask about an attack, a protocol change or a release from the last few weeks.
Not knowing it is fine; having no method is not. Say what you would check, then reason aloud:

1. **What does the attacker or the change control,** and what must be true for it to matter?
2. **Which known class is it?** Injection, supply chain, identity, exposure, cost abuse, or a design
   change you have handled before.
3. **Are we exposed?** Which of our components, versions and settings meet the precondition?
4. **What do we do today,** before a vendor fix, and **how do we make it a permanent test?**

[TH-13](banks/11-emerging-threats.md#th-13-a-new-attack-is-in-the-news-this-morning) is the full
practice question.

## Phrases that help

- "Before I design, can I check three things that change the answer?"
- "Let me put a number on that so we can size it."
- "That part should be code, not the model, because it has to be right every time."
- "Here is how this fails, and here is what stops it spreading."
- "I chose X over Y because of Z. If Z changes, I would switch."
- "I am not sure about that detail. Here is how I would find out in the first week."

## Common ways to lose the round

- Designing for ten minutes before asking a single question.
- Naming tools and frameworks instead of explaining the design.
- Letting the model make decisions that rules, money or law require to be exact.
- No numbers anywhere.
- Only the happy path.
- Arguing with the interviewer's follow-up instead of treating it as a new requirement.

Next: practise with the [question banks](README.md#the-question-banks) and score yourself with the
[scoring rubric](scoring-rubric.md).
