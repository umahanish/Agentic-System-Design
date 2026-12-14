"""Lab 8: concise output. What a Simplified Technical English (STE) style rule saves in decode time, cost and capacity.

    python3 lab08_concise_output.py
    python3 lab08_concise_output.py --file my_answer.md          # lint your own text
    python3 lab08_concise_output.py --turns 15 --prose-share 0.8  # a chattier agent

The three sample answers in samples/ answer the same question. The style rule is in
../prompts/ste-system-prompt.txt. Token counts are estimates (about 4 characters per token);
the optional live path below the lab in labs/README.md gets exact counts from the Claude API.
API prices: Claude pricing page, checked December 14, 2026.
"""

from pathlib import Path

from _cli import parser, table, title
from infer import agent_load as al, costs, hardware, kvcache, models, roofline, simulator as sim, style

HERE = Path(__file__).resolve().parent
SAMPLES = HERE / "samples"
PROMPT = HERE.parent / "prompts" / "ste-system-prompt.txt"
ANSWERS = {"verbose": "verbose.md", "ste": "ste.md", "too_short": "too-short.md"}

# The six things a good answer to samples/question.md must say. A shorter answer is only better if it keeps them.
FACTS = {
    "split TTFT and TPOT": r"TTFT.*TPOT|TPOT.*TTFT",
    "prompt cache hit rate": r"cache hit rate",
    "prefix changed (timestamp, tool order)": r"timestamp",
    "tool result size": r"tool results?",
    "output tokens per call": r"output tokens",
    "roll back": r"roll ?back",
}


def text_file(name: str) -> Path:
    """Resolve --file to a .md or .txt file inside the current folder or this labs folder, or raise ValueError."""
    path = Path(name).resolve()
    roots = (Path.cwd().resolve(), HERE)
    if path.suffix.lower() not in (".md", ".txt") or not path.is_file():
        raise ValueError(f"--file must be an existing .md or .txt file, got {name!r}")
    if not any(path.is_relative_to(r) for r in roots):
        raise ValueError(f"--file must be inside the current folder or {HERE}, got {name!r}")
    return path


def lint_rows(texts: dict[str, str]) -> list[dict]:
    rows = []
    for name, text in texts.items():
        rep = style.lint(text)
        rules = rep.by_rule()
        got = style.coverage(text, FACTS)
        rows.append({"answer": name, "words": style.count_words(text), "est_tokens": style.estimate_tokens(text),
                     "sentences": len(rep.sentences), "adherence": f"{rep.adherence:.0%}",
                     "long": rules[1], "passive": rules[3], "ing": rules[4], "words_rule": rules[5],
                     "filler": rules[6], "facts": f"{sum(got.values())}/{len(got)}"})
    return rows


def main(argv=None):
    p = parser(__doc__.splitlines()[0])
    p.add_argument("--file", help="lint this text file instead of the samples (step 1 only)")
    p.add_argument("--show", type=int, default=6, help="violations to print for the verbose answer")
    p.add_argument("--model-api", default="claude-sonnet-5-5", choices=sorted(costs.API_PRICES))
    p.add_argument("--batch", type=int, default=32, help="decode batch on the self-hosted replica")
    p.add_argument("--turns", type=int, default=8, help="model calls per agent task")
    p.add_argument("--output", type=int, default=400, help="output tokens per agent turn with no style rule")
    p.add_argument("--prose-share", type=float, default=0.6,
                   help="share of each turn's output that is prose (the rest is tool-call JSON or code, which the rule does not shrink)")
    a = p.parse_args(argv)

    if a.file:
        try:
            path = text_file(a.file)
        except ValueError as e:
            p.error(str(e))
        text = path.read_text(encoding="utf-8")
        title(f"Your text: {a.file}")
        table(lint_rows({Path(a.file).name: text}), ["answer", "words", "est_tokens", "sentences", "adherence",
                                                      "long", "passive", "ing", "words_rule", "filler"])
        for v in style.lint(text).violations[: a.show]:
            print(f"  rule {v.rule} ({style.RULES[v.rule]}): {v.detail}")
        return

    texts = {name: (SAMPLES / f).read_text(encoding="utf-8") for name, f in ANSWERS.items()}
    question = (SAMPLES / "question.md").read_text(encoding="utf-8").strip()

    title("Step 1: lint three answers to the same question")
    print(f"Question: {question}\n")
    table(lint_rows(texts), ["answer", "words", "est_tokens", "sentences", "adherence", "long", "passive", "ing",
                             "words_rule", "filler", "facts"])
    rep = style.lint(texts["verbose"])
    print("First violations in the verbose answer:")
    for v in rep.violations[: a.show]:
        print(f"  rule {v.rule} ({style.RULES[v.rule]}): {v.detail}")
    tok = {n: style.estimate_tokens(t) for n, t in texts.items()}
    print(f"\nCheckpoint: the STE answer keeps all {len(FACTS)} facts in {1 - tok['ste'] / tok['verbose']:.0%} fewer tokens. "
          "The shortest answer is not the best one: it lost most of the facts.\n")

    m, g = models.get(a.model), hardware.get(a.gpu)
    kw = {"n_gpus": a.gpus}
    title(f"Step 2: what each answer costs to write ({m.name} on {a.gpus}x {g.name}, batch {a.batch}; Claude API prices)")
    prompt_tokens = 2_000
    rows = []
    for name, n in tok.items():
        one = roofline.single_request(m, g, prompt_tokens, n, **kw)
        busy = roofline.decode(m, g, a.batch, prompt_tokens + n // 2, **kw)
        rows.append({"answer": name, "output_tokens": n,
                     "e2e_s_alone": one["e2e_s"], "e2e_s_batch": one["ttft_s"] + (n - 1) * busy["seconds"],
                     "opus_usd_per_1000": costs.api_cost("claude-opus-5-5", 0, n) * 1000,
                     "sonnet_usd_per_1000": costs.api_cost("claude-sonnet-5-5", 0, n) * 1000,
                     "haiku_usd_per_1000": costs.api_cost("claude-haiku-5-5", 0, n) * 1000})
    table(rows, ["answer", "output_tokens", "e2e_s_alone", "e2e_s_batch", "opus_usd_per_1000",
                 "sonnet_usd_per_1000", "haiku_usd_per_1000"])
    print("Output cost only (input is the same for all three). Decode writes one token per step, so time grows with")
    print("every output token; TTFT does not change. On any server: answer time = TTFT + (output tokens - 1) x TPOT.\n")

    title("Step 3: the rule itself is input you pay for on every call")
    instr = style.estimate_tokens(PROMPT.read_text(encoding="utf-8"))
    pr = costs.API_PRICES[a.model_api]
    saved = tok["verbose"] - tok["ste"]
    rows = []
    for label, price in (("uncached", pr["in"]), ("cached prefix", pr["cache_read"])):
        rows.append({"instruction": label, "instr_tokens": instr, "usd_per_1000_calls": instr * price / 1e6 * 1000,
                     "break_even_saved_tokens": instr * price / pr["out"],
                     "net_usd_per_1000_calls": (saved * pr["out"] - instr * price) / 1e6 * 1000})
    table(rows, ["instruction", "instr_tokens", "usd_per_1000_calls", "break_even_saved_tokens", "net_usd_per_1000_calls"])
    print(f"On {a.model_api}, {saved} output tokens saved per answer. Output costs {pr['out'] / pr['in']:.0f}x input and")
    print(f"{pr['out'] / pr['cache_read']:.0f}x a cache read, so a cached rule pays for itself after a few saved tokens.")
    print("Keep the rule in the stable system prompt, above the cache breakpoint, and never toggle it per call.\n")

    title(f"Step 4: an agent re-reads its own output ({a.turns} turns, {a.output} output tokens per turn without the rule)")
    ratio = tok["ste"] / tok["verbose"]
    concise_out = round(a.output * (1 - a.prose_share) + a.output * a.prose_share * ratio)
    rows = []
    for label, out in (("no rule", a.output), ("STE rule", concise_out)):
        task = al.AgentTask(turns=a.turns, output_per_turn=out)
        calls = al.calls(task)
        last = calls[-1]["input"] + out
        busy = roofline.decode(m, g, a.batch, last // 2, **kw)
        rows.append({"style": label, "out_per_turn": out, "output_total": out * a.turns,
                     "input_total": sum(c["input"] for c in calls), "last_context": last,
                     "kv_mib_last_turn": kvcache.kv_bytes(m, last) / 2**20,
                     "decode_s_per_task": out * a.turns * busy["seconds"],
                     "usd_cached": al.api_cost(task, a.model_api, True)["usd"]})
    table(rows, ["style", "out_per_turn", "output_total", "input_total", "last_context", "kv_mib_last_turn",
                 "decode_s_per_task", "usd_cached"])
    print(f"Only prose shrinks (--prose-share {a.prose_share}); tool calls keep their size. Each turn's output is read again")
    print(f"on every later turn, so {a.output - concise_out} fewer tokens per turn also removes "
          f"{(a.output - concise_out) * a.turns * (a.turns - 1) // 2:,} input tokens from the task.\n")

    title(f"Step 5: shorter answers free the replica ({m.name} on {a.gpus}x {g.name}, SLO TTFT 1 s, TPOT 25 ms)")
    rows = []
    for label, out in (("no rule", tok["verbose"]), ("STE rule", tok["ste"])):
        best = None
        for rate in (1, 2, 3, 4, 6, 8, 10, 12, 16, 20, 24, 32):
            work = sim.make_workload(300, rate, prompt_mean=prompt_tokens, output_mean=out)
            r = sim.simulate(m, g, sim.EngineConfig(prefix_cache=True, n_gpus=a.gpus), work, slo=(1.0, 0.025))
            if r["slo_met_share"] < 0.99:
                break                      # past the knee: higher rates only get worse
            best = (rate, r)
        if best:
            rate, r = best
            rows.append({"style": label, "output_tokens": out, "max_req_per_s_in_SLO": rate,
                         "p99_e2e_s": r["e2e_p99"], "peak_batch": r["peak_batch"]})
        else:
            rows.append({"style": label, "output_tokens": out, "max_req_per_s_in_SLO": 0, "p99_e2e_s": 0.0,
                         "peak_batch": 0})
    table(rows, ["style", "output_tokens", "max_req_per_s_in_SLO", "p99_e2e_s", "peak_batch"])
    print("Each request holds a batch slot and its KV cache until its last token. Fewer output tokens means each")
    print("request leaves sooner, so the same replica serves more requests inside the SLO.")
    print("Checkpoint: the rule cut cost and time, but only an eval on your own tasks shows it kept the quality.\n")


if __name__ == "__main__":
    main()
