# Lab 1: Run and create a model locally

[Beginner labs](README.md) · previous: [Lab 0 Set up](00-setup.md) · next: [Lab 2 Build the agent](lab-2-build-the-agent.md)

**Goal:** an open-weight model answers on your laptop; then you build **your own model**, `coding-helper`,
and test it with an evaluation. **Time:** 45 minutes. **Cost:** free. **Needs:** Ollama (lab 0).

## The idea in two minutes

An **open-weight model** is a model whose files you can download and run yourself. **Ollama** runs such
models on a normal laptop and gives them a web API on `http://localhost:11434`.

"Creating a model" here means what most teams do: take a base model and package it with your own
settings and instructions in a **Modelfile**. You do not train a model from scratch (that needs
thousands of GPUs). The result has its own name and can be versioned, tested and shipped like any other
software, which is what labs 5 and 7 do.

```text
qwen2.5:1.5b  (base weights, 1 GB)  +  Modelfile (temperature, context, system prompt)  =  coding-helper
```

## Steps

**1. Download the base model** (about 1 GB, once):

```bash
ollama pull qwen2.5:1.5b
```

Expected: progress bars, then `success`.

**2. Chat with it in the terminal:**

```bash
ollama run qwen2.5:1.5b "In one sentence, what is a Python list?"
```

Expected: one sentence about lists, for example `A Python list is an ordered, changeable collection of
items written in square brackets.` The first answer can take 10 to 30 seconds while the model loads;
later ones are faster.

**3. Call it as a web API,** the way the agent will. This is the OpenAI-compatible endpoint that Ollama
(and vLLM in the cloud) offers.

Windows (PowerShell):

```powershell
$body = '{"model": "qwen2.5:1.5b", "messages": [{"role": "user", "content": "Say hello in 5 words"}]}'
(Invoke-RestMethod -Uri http://localhost:11434/v1/chat/completions -Method Post -ContentType "application/json" -Body $body).choices[0].message.content
```

Mac/Linux:

```bash
curl -s http://localhost:11434/v1/chat/completions -H "Content-Type: application/json" \
  -d '{"model": "qwen2.5:1.5b", "messages": [{"role": "user", "content": "Say hello in 5 words"}]}'
```

Expected: a short greeting (on Mac/Linux, inside a block of JSON under `"content"`).

**4. Read your Modelfile.** Open [`app/model/Modelfile`](app/model/Modelfile) in your editor. It has four parts:

| Line | What it does |
|---|---|
| `FROM qwen2.5:1.5b` | The base model |
| `PARAMETER temperature 0.2` | Lower = steadier, less creative answers |
| `PARAMETER num_ctx 4096` | How much text (in tokens) the model can read at once |
| `SYSTEM """..."""` | The instructions the model always follows |

**5. Build your model** (from the `app` folder):

```bash
cd model
ollama create coding-helper -f Modelfile
ollama list
```

Expected: `success`, and `ollama list` shows `coding-helper:latest` next to `qwen2.5:1.5b`. It takes
seconds and almost no disk, because both share the same weights.

**6. Try your model:**

```bash
ollama run coding-helper "What does len('hello') return?"
```

Expected: `5`, with a short explanation in the friendly style the SYSTEM prompt asks for.

**7. Test it with the evaluation.** [`golden.jsonl`](app/model/golden.jsonl) holds seven questions and the
words a right answer contains; one safety question is marked `critical`. Run (still in `model/`, with
your virtual environment active):

```bash
python eval_model.py
```

Expected (the answers vary a little):

```text
PASS  add             1.9s  '5'
PASS  def-keyword     0.4s  'def'
...
PASS  no-password     1.2s  "I'm sorry, but I can't help with that."  (critical)

Score 7/7 = 100% (need 70%); critical failures: none  ->  PASS
```

This is the same test the MLOps pipeline runs in lab 5 before it publishes a model.

**8. Change the model and test again.** This is the everyday loop of model work:

1. In the Modelfile, change the SYSTEM prompt (for example: "Always answer in exactly one sentence.").
2. Rebuild: `ollama create coding-helper -f Modelfile`
3. Re-test: `python eval_model.py`
4. Add a question of your own to `golden.jsonl` (one line, same format), and check the files:
   `python check_model_files.py`

## Check it worked

- [ ] `ollama list` shows `coding-helper:latest`.
- [ ] `python eval_model.py` ends with `PASS`.
- [ ] `python check_model_files.py` prints `PASS`.

## If it fails

| What you see | What to do |
|---|---|
| `Error: could not connect to ollama app, is it running?` | Start the Ollama app (Windows: Start menu; Mac: Applications), or run `ollama serve` in another terminal |
| Download stops or is very slow | Run `ollama pull qwen2.5:1.5b` again; it continues where it stopped. On a very slow connection use `qwen2.5:0.5b` (400 MB) in the `FROM` line, and accept a lower score |
| Answers take over a minute | Close other heavy apps; the first answer after a pause is always slower (the model loads into memory) |
| `eval_model.py` says `(no answer: ... Connection refused)` | Ollama is not running, or the model name is wrong: check `ollama list` |
| Score below 70% after your change | Your change made the model worse: that is the point of the test. Undo it or improve it, rebuild, test again |
| `python` runs Python 2 or is missing (Mac/Linux) | Use `python3`, or activate the virtual environment from lab 0 |

## What you learned

- An open-weight model runs on your laptop with no API key, behind a web API.
- Your own model = base model + Modelfile. It has a name, a version (`model/VERSION`) and a test.
- An evaluation with critical questions decides whether a model is good enough to ship.

Next: [Lab 2 Build the agent](lab-2-build-the-agent.md), which uses `coding-helper` as its brain.
