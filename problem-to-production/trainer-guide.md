# Trainer guide

For a trainer teaching engineers who will build and run agents in production. The module is designed as
eight sessions of about 3 hours, one per stage, plus a capstone. It works in person or online.

## What makes this module land

Students remember stories, wins and failures they caused themselves. Every session has all three:

1. **A real incident** at the start (Air Canada, the $1 car, EchoLeak, DPD, Replit, Knight Capital) that
   the stage would have prevented. Tell it as a story, then ask "which line in today's work would have
   stopped it?" and come back to it at the end.
2. **A hands-on win in the first 30 minutes.** Every lab demo runs in seconds with no keys or installs.
   Let students see it work before they write anything.
3. **A failure drill** they cause on purpose: break the KV cache setting, beat the injection screen, find
   the knee, fail the provider, watch the canary roll back.

Keep one storyline: Brightly Bank, from a vague "we want an AI agent" to a launch with a rollback. By
stage 8 students should feel they shipped it.

## Before the course

1. From the repository root run `python3 problem-to-production/run_all_checks.py`. Every line should say `PASS`.
2. Install Docker and run the stage 4 sandbox once yourself (about 10 minutes, most of it the image pull).
   Plan for slow conference Wi-Fi: pull `vllm/vllm-openai-cpu:v0.35.0` (about 7 GB) before the day, or run
   the sandbox as a demo from your machine.
3. Check the prices and versions in [sources.md](sources.md). If the date is more than a month old, check
   the pricing page and update `PRICES` in `labs/solutions/lab02.py` and the table in the
   [tokenomics deep dive](deep-dives/tokenomics-and-inference.md).
4. Read the [worked example](worked-example/README.md) end to end: it is your answer key for the templates.

## Session plan (each about 3 hours)

| Time | Block | Notes |
|---|---|---|
| 0:00 | The incident | 10 minutes. Story, then "what failed: the model, or the system around it?" |
| 0:10 | The stage in one picture | The [stage map](assets/stage-map.svg) and the stage's own diagram. Where are we in the bank's journey? |
| 0:20 | First win | `python3 run_stage.py N`. Read the output together |
| 0:35 | Steps and deliverables | Walk the stage guide. Show the template, then the worked example |
| 1:15 | Break | |
| 1:25 | Lab | Pairs write `exercises/labNN.py` with `check.py`, then `run_stage.py N --mine` |
| 2:15 | Failure drill | The stage's "Try this" |
| 2:35 | Exit gate | Each pair marks the gate for the bank: which lines have evidence? |
| 2:50 | Check yourself | The stage's questions and the four quiz questions for it |

For the 0:10 block, the [visual journey](visual-journey/README.md) has one picture per phase, each with a
suggested way to reveal it, the questions to ask, where learners get stuck and how to assess. Show the
previous phase's picture first, ask what is missing, then reveal the new one.

## Per stage: what to emphasise

| Stage | The point to land | Drill | Watch for |
|---|---|---|---|
| 1 | What your agent says, your company has said | Lint "fast and secure" until it passes | Students jumping to models and tools |
| 2 | Cost is per token, for ever; caching is the biggest lever | The CISO wants everything self-hosted: compute break-even | Pricing one call instead of a month |
| 3 | The model proposes, the gateway decides; routing is a capacity decision | Payday peak factor 5 | Threat models with no tests |
| 4 | Meet the failures on a laptop | Remove `VLLM_CPU_KVCACHE_SPACE`, read the logs | Docker problems eating the session: have the mock as a fallback |
| 5 | Anything the model reads can carry instructions | Beat the injection screen, then show the gateway still holds | "We'll add security later" |
| 6 | Plan from the last step inside the SLO | Slower tokens move the knee | Reporting maximum throughput |
| 7 | One blocker means no-go | Close the blocker; add their own | Runbooks that say "investigate" |
| 8 | Release in steps; roll back by rule | Tighten the cost gate: catch the prompt at 5% | Treating launch as the end |

## Teaching moments

- **"Why not just tell the model the limit?"** Run stage 5 and point at the gateway lines in the trace.
  Then ask a student to write an injection that the screen misses: they will, in minutes.
- **The NO-GO in stage 7 annoys people.** Good. Ask what they would say to the regulator after a launch
  with the load test still open.
- **The vLLM sandbox model talks nonsense.** That is on purpose: the lesson is the plumbing. If students
  want real answers, the GPU profile serves a small real model, or point the labs at any
  OpenAI-compatible endpoint with `--base-url`.
- **Numbers on a laptop differ from the guide.** Also on purpose: the method, not the number, is the
  skill. Ask each pair to report their own knee.

## Shorter formats

| Format | Use |
|---|---|
| One day (6 hours) | Stages 1, 3, 5 and 8 with their labs; stages 2, 4, 6 and 7 as 10-minute walk-throughs of their demos |
| Half day (3 hours) | The stage map, stages 5 and 8 labs, the quiz questions 10, 17, 21, 25 and 29 |
| Self-study | Stage guides in order, each lab with `check.py`, the quiz at the end |

## Assessment

- **Formative**: the four quiz questions at the end of each stage.
- **Summative**: the whole [quiz](quiz.md) (pass mark 24 of 32) and the [capstone](capstone.md) with its
  marking scheme.

## If something breaks in class

| Problem | Fix |
|---|---|
| Docker image pull too slow | Use the mock (`docker compose up` without a profile, or no Docker at all); show vLLM from your machine |
| `make_tiny_model.py` says numpy is missing | `python3 -m pip install numpy tokenizers safetensors`, or skip rung 3 |
| A port is in use | Change the left side of the port mapping in `compose.yaml`, or `--port` on the mock |
| Load test numbers look odd | Close other programs; run each step for longer with `--seconds 10` |
