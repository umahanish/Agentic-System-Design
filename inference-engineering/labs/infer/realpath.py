"""Optional real measurements. Nothing here runs unless you ask for it.

Two paths:

1. A local OpenAI-compatible server (vLLM, SGLang, llama.cpp `llama-server`,
   Ollama). Free, runs on your machine. Uses only the standard library.
       python3 -m infer.realpath local --url http://localhost:8000/v1 --model <name>

2. The Claude API with streaming and prompt caching. Costs a few cents.
   Needs `pip install anthropic` and credentials:
       ant auth login   # or set ANTHROPIC_API_KEY
       python3 -m infer.realpath claude --model claude-haiku-5-5

Both print TTFT, mean time per output token and output tokens per second,
the same metrics the simulator reports, so you can put real numbers next to
the model's predictions.

3. Lab 8 on the Claude API: exact token counts for the sample answers, then the
   same question asked with and without the STE style rule. Costs a few cents.
       python3 -m infer.realpath style --model claude-haiku-5-5
"""

from __future__ import annotations

import argparse
import json
import time
import urllib.parse
import urllib.request

PROMPT = ("You are a support agent for an online bookstore. " * 40).strip()
QUESTION = "In three short sentences, explain what a KV cache is."


def _report(name: str, start: float, first: float | None, end: float, tokens: int, extra: str = "") -> dict:
    ttft = (first - start) if first else float("nan")
    gen = (end - first) if first else float("nan")
    tpot = gen / max(tokens - 1, 1)
    out = {"run": name, "ttft_s": ttft, "tpot_s": tpot, "e2e_s": end - start,
           "output_tokens": tokens, "output_tok_per_s": tokens / (end - start) if end > start else 0}
    print(f"{name:<14} TTFT {ttft*1000:7.0f} ms | TPOT {tpot*1000:6.1f} ms | "
          f"E2E {out['e2e_s']:5.2f} s | {tokens} tokens {extra}")
    return out


# This timer only talks to a server on this machine. For a server on another machine (a GPU box),
# forward its port first:  ssh -L 8000:localhost:8000 gpu-box   and then use --url http://localhost:8000/v1
LOCAL_HOSTS = {"localhost": "localhost", "127.0.0.1": "127.0.0.1", "::1": "[::1]"}


def local_endpoint(url: str) -> str:
    """Return the /chat/completions address for a server on this machine, or raise ValueError."""
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ("http", "https"):
        raise ValueError(f"--url must start with http:// or https://, got {url!r}")
    if parts.username or parts.password or parts.query or parts.fragment:
        raise ValueError(f"--url must be a plain server address like http://localhost:8000/v1, got {url!r}")
    host = LOCAL_HOSTS.get(parts.hostname or "")
    if host is None:
        raise ValueError(f"--url must point at this machine (localhost, 127.0.0.1 or ::1), got {parts.hostname!r}. "
                         "For a remote GPU box, run: ssh -L 8000:localhost:8000 <gpu-box>")
    scheme = "https" if parts.scheme == "https" else "http"
    port = f":{parts.port}" if parts.port else ""
    return f"{scheme}://{host}{port}{parts.path.rstrip('/')}/chat/completions"


def stream_openai_compatible(url: str, model: str, prompt: str, max_tokens: int = 128, timeout: float = 120) -> dict:
    """Stream /chat/completions over SSE and time each chunk. Counts chunks as tokens (close enough for most servers).
    Only servers on this machine are allowed: see local_endpoint()."""
    endpoint = local_endpoint(url)
    body = json.dumps({"model": model, "stream": True, "max_tokens": max_tokens, "temperature": 0,
                       "messages": [{"role": "system", "content": PROMPT},
                                    {"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request(endpoint, data=body,
                                 headers={"Content-Type": "application/json"})
    start = time.perf_counter()
    first = None
    tokens = 0
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        for raw in resp:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            try:
                chunk = json.loads(data)
            except json.JSONDecodeError:
                continue
            choices = chunk.get("choices") or [{}]
            text = (choices[0].get("delta") or {}).get("content")
            if text:
                tokens += 1
                if first is None:
                    first = time.perf_counter()
    end = time.perf_counter()
    return {"start": start, "first": first, "end": end, "tokens": tokens}


def run_local(url: str, model: str, runs: int) -> list[dict]:
    results = []
    for i in range(runs):
        r = stream_openai_compatible(url, model, QUESTION)
        # run 1 is cold; later runs reuse the system-prompt prefix if the server has prefix caching on
        results.append(_report(f"local run {i+1}", r["start"], r["first"], r["end"], r["tokens"]))
    return results


def run_claude(model: str, runs: int) -> list[dict]:  # pragma: no cover - needs network and credentials
    try:
        import anthropic
    except ImportError:
        raise SystemExit("pip install anthropic   (then: ant auth login   # or set ANTHROPIC_API_KEY)")
    client = anthropic.Anthropic()
    system = PROMPT * 4          # long enough to pass the minimum cacheable prefix
    results = []
    for i in range(runs):
        kwargs = {"model": model, "max_tokens": 300, "system": system,
                  "cache_control": {"type": "ephemeral"},
                  "output_config": {"effort": "low"},
                  "messages": [{"role": "user", "content": QUESTION}]}
        start = time.perf_counter()
        first = None
        with client.messages.stream(**kwargs) as stream:
            for text in stream.text_stream:
                if text and first is None:
                    first = time.perf_counter()
            msg = stream.get_final_message()
        end = time.perf_counter()
        if msg.stop_reason == "refusal":
            print("The model declined this request; try a different prompt.")
            break
        u = msg.usage
        extra = (f"| cache read {u.cache_read_input_tokens or 0} / write {u.cache_creation_input_tokens or 0} "
                 f"/ uncached {u.input_tokens}")
        results.append(_report(f"claude run {i+1}", start, first, end, u.output_tokens, extra))
    return results


def run_style(model: str, runs: int) -> list[dict]:  # pragma: no cover - needs network and credentials
    """Lab 8 live: exact token counts, then answers with and without the STE system prompt."""
    try:
        import anthropic
    except ImportError:
        raise SystemExit("pip install anthropic   (then: ant auth login   # or set ANTHROPIC_API_KEY)")
    from pathlib import Path
    from . import style

    labs = Path(__file__).resolve().parent.parent
    question = (labs / "samples" / "question.md").read_text(encoding="utf-8").strip()
    rule = (labs.parent / "prompts" / "ste-system-prompt.txt").read_text(encoding="utf-8").strip()
    client = anthropic.Anthropic()

    print("Exact input tokens (count_tokens, free) next to the 4-characters-per-token estimate:")
    for name in ("verbose.md", "ste.md", "too-short.md"):
        text = (labs / "samples" / name).read_text(encoding="utf-8")
        exact = client.messages.count_tokens(model=model, messages=[{"role": "user", "content": text}]).input_tokens
        print(f"  {name:13} exact {exact:5d}   estimate {style.estimate_tokens(text):5d}")

    results = []
    for label, system in (("no rule", None), ("STE rule", rule)):
        for i in range(runs):
            kwargs = {"model": model, "max_tokens": 2000, "output_config": {"effort": "low"},
                      "messages": [{"role": "user", "content": question}]}
            if system:
                kwargs["system"] = [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}]
            start = time.perf_counter()
            first = None
            with client.messages.stream(**kwargs) as stream:
                for text in stream.text_stream:
                    if text and first is None:
                        first = time.perf_counter()
                msg = stream.get_final_message()
            end = time.perf_counter()
            if msg.stop_reason == "refusal":
                print("The model declined this request; try a different prompt.")
                return results
            answer = "".join(b.text for b in msg.content if b.type == "text")
            rep = style.lint(answer)
            extra = (f"| words {style.count_words(answer)} | lint adherence {rep.adherence:.0%} "
                     f"| input {msg.usage.input_tokens} (output tokens include thinking)")
            results.append(_report(f"{label} run {i+1}", start, first, end, msg.usage.output_tokens, extra))
    return results


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    lp = sub.add_parser("local", help="a local OpenAI-compatible server")
    lp.add_argument("--url", default="http://localhost:8000/v1")
    lp.add_argument("--model", required=True)
    lp.add_argument("--runs", type=int, default=3)
    cp = sub.add_parser("claude", help="the Claude API (costs a few cents)")
    cp.add_argument("--model", default="claude-haiku-5-5")
    cp.add_argument("--runs", type=int, default=3)
    sp = sub.add_parser("style", help="lab 8: answers with and without the STE rule on the Claude API (costs a few cents)")
    sp.add_argument("--model", default="claude-haiku-5-5")
    sp.add_argument("--runs", type=int, default=2)
    a = p.parse_args(argv)
    if a.cmd == "style":
        run_style(a.model, a.runs)
    elif a.cmd == "local":
        try:
            local_endpoint(a.url)
        except ValueError as e:
            p.error(str(e))
        run_local(a.url, a.model, a.runs)
    else:
        run_claude(a.model, a.runs)


if __name__ == "__main__":
    main()
