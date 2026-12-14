"""Tests for the clinical STE rewriter agent (infer/ste_agent.py) and lab 10. Standard library only.
No network: the Claude path uses a fake streaming client and the local path a fake server on 127.0.0.1.
The LangGraph test runs only when langgraph is installed.

    python3 -m unittest discover -s tests      (from inference-engineering/labs)
"""

import contextlib
import io
import json
import os
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

LABS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LABS))

import lab10_clinical_ste_agent as lab10  # noqa: E402
from infer import costs, ste_agent as sa, style  # noqa: E402
from solutions import lab10 as sol  # noqa: E402

DOCS = {name: (LABS / "lab10" / "samples" / name).read_text(encoding="utf-8") for name in lab10.DOCS}


def offline_app(engine="mini", max_attempts=sa.MAX_ATTEMPTS, audit=False):
    models = sa.ScriptedModels()
    return sa.build_graph(sa.Models(models, models, models if audit else None), engine, max_attempts)


class Linter(unittest.TestCase):
    def test_banned_word_in_any_form(self):
        r = sa.lint_draft("The nurse administered the study drug.", "study drug", ["study drug"])
        self.assertIn('banned word "administered": use "give"', r.errors)

    def test_banned_word_inside_a_protected_term_is_allowed(self):
        r = sa.lint_draft("Facilitated diffusion moves glucose.", "Facilitated diffusion moves glucose.",
                          ["facilitated diffusion"])
        self.assertEqual(r.errors, [])

    def test_missing_term_and_number(self):
        r = sa.lint_draft("Give the drug every day.", "Give 2.5 mg of the study drug daily.", ["study drug"])
        self.assertIn('missing protected term "study drug": copy it exactly', r.errors)
        self.assertIn('missing number "2.5" from the source', r.errors)

    def test_long_sentence_blocks(self):
        long = " ".join(["word"] * 30) + "."
        r = sa.lint_draft(long, long, [])
        self.assertTrue(any("30 words" in e for e in r.errors))

    def test_efficacy_is_not_banned(self):
        self.assertNotIn("efficacy", sa.BANNED)

    def test_abbreviations_and_decimals_do_not_split(self):
        text = DOCS["dosing-note.txt"]
        self.assertEqual(len(style.split_sentences(text)), 3)
        self.assertEqual(len(sol.split_sentences(text)), 3)
        self.assertGreater(len(sa.naive_split(text)), 3)

    def test_grounding_drops_made_up_terms(self):
        kept = sa.grounded_terms(["vaccine", "randomized controlled trial"], DOCS["trial-overview.txt"])
        self.assertEqual(kept, ["vaccine"])

    def test_solution_matches_module(self):
        for word in ["administer", "evaluate", "assess", "prior to", "utilize"]:
            self.assertEqual(sol.banned_forms(word), sa.banned_forms(word))
        state = {"status": "needs_revision", "attempts": 2}
        self.assertEqual(sol.route_after_linter(state), sa.route_after_linter(state))


class Prompts(unittest.TestCase):
    def test_system_prompt_is_long_enough_to_cache(self):
        self.assertGreaterEqual(style.estimate_tokens(sa.system_prompt()), sa.MIN_CACHEABLE)
        self.assertLess(style.estimate_tokens(sa.TRIAGE_PROMPT), sa.MIN_CACHEABLE)

    def test_addendum_lists_every_clinical_word(self):
        addendum = (sa.PROMPTS / "clinical-ste-addendum.txt").read_text(encoding="utf-8")
        for word, simple in sa.CLINICAL_SIMPLE_WORDS.items():
            self.assertIn(f"{word} -> {simple}", addendum)

    def test_system_prompt_is_fixed_text(self):
        ste = (sa.PROMPTS / "ste-system-prompt.txt").read_text(encoding="utf-8").strip()
        self.assertTrue(sa.system_prompt().startswith(ste))      # lab 8's rule, unchanged, comes first
        self.assertNotIn("SOURCE TEXT:", sa.system_prompt())   # the changing part goes in the user turn


class Graph(unittest.TestCase):
    def test_three_paths(self):
        app = offline_app()
        got = {name: sa.run(app, name, text) for name, text in DOCS.items()}
        self.assertEqual((got["trial-overview.txt"]["status"], got["trial-overview.txt"]["attempts"]), ("approved", 2))
        self.assertEqual((got["dosing-note.txt"]["status"], got["dosing-note.txt"]["attempts"]), ("approved", 1))
        self.assertEqual((got["consent-notice.txt"]["status"], got["consent-notice.txt"]["attempts"]),
                         ("needs_human_review", 3))
        nodes = [c["node"] for c in got["trial-overview.txt"]["calls"]]
        self.assertEqual(nodes, ["triage", "rewriter", "linter", "rewriter", "linter"])

    def test_max_attempts_is_respected(self):
        st = sa.run(offline_app(max_attempts=1), "t", DOCS["trial-overview.txt"])
        self.assertEqual((st["status"], st["attempts"]), ("needs_human_review", 1))

    def test_prompt_cache_writes_once_then_reads(self):
        st = sa.run(offline_app(), "t", DOCS["trial-overview.txt"])
        rewrites = [c for c in st["calls"] if c["node"] == "rewriter"]
        self.assertGreater(rewrites[0]["cache_write"], 0)
        self.assertEqual(rewrites[1]["cache_write"], 0)
        self.assertEqual(rewrites[1]["cache_read"], rewrites[0]["cache_write"])
        triage = st["calls"][0]
        self.assertEqual(triage["cache_write"] + triage["cache_read"], 0)   # below the minimum: never cached

    def test_refusal_goes_to_a_person(self):
        class Refuses(sa.ScriptedModels):
            def rewrite(self, *args):
                raise sa.Refused("rewriter model declined the request")
        models = Refuses()
        st = sa.run(sa.build_graph(sa.Models(models, models), "mini"), "t", DOCS["dosing-note.txt"])
        self.assertEqual(st["status"], "needs_human_review")
        self.assertEqual([c["node"] for c in st["calls"]], ["triage", "rewriter", "human_review"])

    def test_recursion_limit(self):
        g = sa.MiniGraph(sa.State)
        g.add_node("loop", lambda s: {"calls": [{}]})
        g.add_edge(sa.START, "loop")
        g.add_edge("loop", "loop")
        app = g.compile()
        with self.assertRaises(RecursionError):
            app.invoke({"calls": []}, {"recursion_limit": 5})

    @unittest.skipUnless(sa.langgraph_available(), "langgraph is not installed")
    def test_langgraph_and_minigraph_agree(self):
        for name, text in DOCS.items():
            a, b = sa.run(offline_app("langgraph"), name, text), sa.run(offline_app("mini"), name, text)
            self.assertEqual((a["status"], a["attempts"], a["draft"]), (b["status"], b["attempts"], b["draft"]))
            self.assertEqual([c["node"] for c in a["calls"]], [c["node"] for c in b["calls"]])

    def test_what_if_plans_cost_more(self):
        app = offline_app()
        calls = [c for name, text in DOCS.items() for c in sa.run(app, name, text)["calls"]]
        base = sa.what_if(calls)["usd"]
        self.assertAlmostEqual(base, sum(c["usd"] for c in calls), places=9)
        for kwargs in ({"cache": False}, {"triage_model": sa.REWRITE_MODEL}, {"judge_model": sa.REWRITE_MODEL}):
            self.assertGreater(sa.what_if(calls, **kwargs)["usd"], base, kwargs)


class AuditGraph(unittest.TestCase):
    """The five-node graph of the lab's architecture diagram: triage, rewriter, linter, audit, human_review."""

    def test_four_paths(self):
        app = offline_app(audit=True)
        got = {name: sa.run(app, name, text) for name, text in DOCS.items()}
        self.assertEqual(sa.path(got["trial-overview.txt"]),
                         "triage -> rewriter -> linter -> rewriter (retry 1) -> linter -> audit -> END")
        self.assertEqual(got["dosing-note.txt"]["status"], "approved")
        self.assertTrue(got["dosing-note.txt"]["audit_passed"])
        consent = got["consent-notice.txt"]
        self.assertEqual((consent["status"], consent["attempts"]), ("needs_human_review", sa.MAX_ATTEMPTS))
        self.assertNotIn("audit", [c["node"] for c in consent["calls"]])    # the breaker opened before the audit
        fasting = got["fasting-note.txt"]
        self.assertEqual(sa.path(fasting), "triage -> rewriter -> linter -> audit -> human_review")
        self.assertEqual(fasting["errors"], [])                               # the linter could not see it
        self.assertIn("Item 3", fasting["audit_findings"][0])

    def test_offline_audit_of_new_text_goes_to_a_person(self):
        st = sa.run(offline_app(audit=True), "new", "Give the study drug at Week 4.")
        self.assertEqual(st["audit_findings"], [sa.OFFLINE_AUDIT_FINDING])
        self.assertEqual(st["status"], "needs_human_review")

    def test_routes(self):
        self.assertEqual(sa.route_after_linter({"status": "passed_linter", "attempts": 3}), "audit")
        self.assertEqual(sa.route_after_linter({"status": "needs_revision", "attempts": 1 + sa.MAX_RETRIES}),
                         "human_review")
        self.assertEqual(sa.route_after_audit({"status": "approved"}), sa.END)
        self.assertEqual(sa.route_after_audit({"status": "needs_human_review"}), "human_review")
        self.assertEqual(sa.MAX_ATTEMPTS, 1 + sa.MAX_RETRIES)
        for state in ({"status": "passed_linter", "attempts": 1}, {"status": "approved", "attempts": 3},
                      {"status": "needs_revision", "attempts": 3}):
            self.assertEqual(sol.route_after_linter(state), sa.route_after_linter(state))

    def test_audit_refusal_goes_to_a_person(self):
        class Refuses(sa.ScriptedModels):
            def audit(self, *args):
                raise sa.Refused("audit model declined the request")
        models = Refuses()
        st = sa.run(sa.build_graph(sa.Models(models, models, models), "mini"), "d", DOCS["dosing-note.txt"])
        self.assertEqual([c["node"] for c in st["calls"]][-2:], ["audit", "human_review"])
        self.assertEqual(st["review_reason"], "audit model declined the request")

    def test_each_model_call_has_ttft_and_tpot(self):
        st = sa.run(offline_app(audit=True), "d", DOCS["dosing-note.txt"])
        for c in st["calls"]:
            if c["node"] in ("triage", "rewriter", "audit"):
                self.assertGreater(c["ttft_s"], 0)
                self.assertGreater(c["tpot_s"], 0)
                self.assertLess(c["ttft_s"], c["latency_s"])
            else:
                self.assertIsNone(c["ttft_s"])
        audit = st["calls"][-1]
        self.assertGreater(audit["ttft_s"], st["calls"][1]["ttft_s"])         # thinking comes before the first token

    def test_triage_flags_words_to_replace(self):
        self.assertEqual(sa.flag_words(DOCS["dosing-note.txt"], ["study drug"]),
                         ["administer", "assess", "discontinue", "prior to"])
        st = sa.run(offline_app(audit=True), "d", DOCS["dosing-note.txt"])
        self.assertIn("prior to", st["flagged_words"])

    def test_linter_blocks_passive_voice(self):
        r = sa.lint_draft("The data was collected by the team.", "The data was collected by the team.", [])
        self.assertIn('passive: "was collected": write it in the active voice', r.errors)

    def test_audit_prompt_caches(self):
        self.assertGreaterEqual(style.estimate_tokens(sa.audit_prompt()), sa.MIN_CACHEABLE)
        self.assertIn("not a regulatory standard operating procedure", sa.audit_prompt())

    def test_audit_costs_and_plans(self):
        app = offline_app(audit=True)
        calls = [c for name, text in DOCS.items() for c in sa.run(app, name, text)["calls"]]
        base = sa.what_if(calls)["usd"]
        self.assertAlmostEqual(base, sum(c["usd"] for c in calls), places=9)
        self.assertLess(sa.what_if(calls, audit_model=None)["usd"], base)
        for _, kwargs in lab10.PLANS[1:-1]:
            self.assertGreater(sa.what_if(calls, **kwargs)["usd"], base, kwargs)

    @unittest.skipUnless(sa.langgraph_available(), "langgraph is not installed")
    def test_langgraph_and_minigraph_agree(self):
        for name, text in DOCS.items():
            a = sa.run(offline_app("langgraph", audit=True), name, text)
            b = sa.run(offline_app("mini", audit=True), name, text)
            self.assertEqual((a["status"], a["attempts"], a.get("audit_passed")),
                             (b["status"], b["attempts"], b.get("audit_passed")))
            self.assertEqual(sa.path(a), sa.path(b))


def fake_reply(text, model, usage):
    return SimpleNamespace(stop_reason="end_turn", model=model, content=[SimpleNamespace(type="text", text=text)],
                           usage=SimpleNamespace(**usage))


class FakeStream:
    """What client.messages.stream(...) returns: a context manager that yields events, then the final message."""

    def __init__(self, reply):
        self.reply = reply

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def __iter__(self):
        yield SimpleNamespace(type="message_start")
        yield SimpleNamespace(type="content_block_start")
        for _ in range(3):
            yield SimpleNamespace(type="content_block_delta", delta=SimpleNamespace(type="text_delta", text="x"))
        yield SimpleNamespace(type="message_stop")

    def get_final_message(self):
        return self.reply


class FakeMessages:
    def __init__(self, reply):
        self.reply, self.sent = reply, []

    def create(self, **kwargs):
        self.sent.append(kwargs)
        return self.reply

    def stream(self, **kwargs):
        self.sent.append(kwargs)
        return FakeStream(self.reply)


class Claude(unittest.TestCase):
    def setUp(self):
        usage = {"input_tokens": 120, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0, "output_tokens": 20}
        self.triage = FakeMessages(fake_reply(json.dumps({"preserved_terms": ["study drug"]}), "claude-haiku-5-5", usage))
        rewrite_usage = dict(usage, cache_read_input_tokens=1100)
        self.rewrite = FakeMessages(fake_reply("Give 2.5 mg of the study drug.", "claude-sonnet-5-5", rewrite_usage))
        client = SimpleNamespace(messages=self.triage, beta=SimpleNamespace(messages=self.rewrite))
        self.models = sa.ClaudeModels(client)
        verdict = {"passed": False, "findings": ["Item 3 (timing and order): before became after."]}
        self.audit = FakeMessages(fake_reply(json.dumps(verdict), "claude-opus-5-5", dict(usage, output_tokens=400)))
        self.audit_models = sa.ClaudeModels(SimpleNamespace(messages=self.triage, beta=SimpleNamespace(messages=self.audit)))

    def test_triage_request(self):
        terms, rec = self.models.triage("Give 2.5 mg of the study drug.")
        sent = self.triage.sent[0]
        self.assertEqual(terms, ["study drug"])
        self.assertEqual(sent["model"], "claude-haiku-5-5")
        self.assertEqual(sent["output_config"]["format"]["type"], "json_schema")
        self.assertNotIn("temperature", sent)
        self.assertAlmostEqual(rec["usd"], costs.api_cost("claude-haiku-5-5", 120, 20))

    def test_rewrite_request_caches_the_system_prompt(self):
        draft, rec = self.models.rewrite("src", ["study drug"], "", [])
        sent = self.rewrite.sent[0]
        self.assertEqual(draft, "Give 2.5 mg of the study drug.")
        self.assertEqual(sent["system"][0]["cache_control"], {"type": "ephemeral"})
        self.assertEqual(sent["system"][0]["text"], sa.system_prompt())
        self.assertEqual(sent["fallbacks"], "default")
        self.assertIn("server-side-fallback-2026-07-01", sent["betas"])
        self.assertNotIn("temperature", sent)
        self.assertEqual(rec["cache_read"], 1100)

    def test_refusal_is_raised(self):
        self.rewrite.reply.stop_reason = "refusal"
        with self.assertRaises(sa.Refused):
            self.models.rewrite("src", [], "", [])

    def test_feedback_carries_the_previous_draft(self):
        self.models.rewrite("src", ["study drug"], "Old draft.", ['banned word "assess": use "check"'])
        prompt = self.rewrite.sent[0]["messages"][0]["content"]
        self.assertIn("PREVIOUS DRAFT:\nOld draft.", prompt)
        self.assertIn("LINTER FEEDBACK", prompt)

    def test_audit_request_uses_a_reasoning_model_and_a_cached_checklist(self):
        passed, findings, rec = self.audit_models.audit("Fast before the blood draw.", "Do not eat after the blood draw.")
        sent = self.audit.sent[0]
        self.assertFalse(passed)
        self.assertEqual(findings, ["Item 3 (timing and order): before became after."])
        self.assertEqual(sent["model"], "claude-opus-5-5")
        self.assertEqual(sent["thinking"], {"type": "adaptive"})
        self.assertEqual(sent["output_config"]["format"]["schema"], sa.AUDIT_SCHEMA)
        self.assertEqual(sent["system"][0]["text"], sa.audit_prompt())
        self.assertEqual(sent["system"][0]["cache_control"], {"type": "ephemeral"})
        self.assertEqual(sent["fallbacks"], "default")
        self.assertEqual((rec["node"], rec["output"]), ("audit", 400))

    def test_every_call_streams_and_is_timed(self):
        _, rec = self.models.triage("Give 2.5 mg of the study drug.")
        self.assertIsNotNone(rec["ttft_s"])
        self.assertGreaterEqual(rec["latency_s"], rec["ttft_s"])
        self.assertGreaterEqual(rec["tpot_s"], 0.0)

    def test_ttft_waits_for_text_after_hidden_thinking(self):
        class ThinkingStream(FakeStream):
            def __iter__(self):
                yield SimpleNamespace(type="content_block_delta", delta=SimpleNamespace(type="signature_delta"))
                time.sleep(0.02)
                yield SimpleNamespace(type="content_block_delta", delta=SimpleNamespace(type="text_delta", text="x"))

        reply = SimpleNamespace(usage=SimpleNamespace(output_tokens=400),
                                content=[SimpleNamespace(type="thinking", thinking=""),
                                         SimpleNamespace(type="text", text="y" * 40)])
        api = SimpleNamespace(stream=lambda **kw: ThinkingStream(reply))
        _, ttft, tpot, total = sa._stream(api)
        self.assertGreaterEqual(ttft, 0.02)        # the signature delta is not the first token
        self.assertLessEqual(ttft, total)
        self.assertGreaterEqual(tpot, 0.0)

    def test_flagged_words_reach_the_rewriter(self):
        self.models.rewrite("src", [], "", [], ["administer", "prior to"])
        prompt = self.rewrite.sent[0]["messages"][0]["content"]
        self.assertIn("WORDS TO REPLACE: administer -> give; prior to -> before", prompt)


class FakeSLM(BaseHTTPRequestHandler):
    reject_json_mode = False

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.reject_json_mode and "response_format" in body:
            self.send_response(400)
            self.end_headers()
            return
        content = '```json\n{"preserved_terms": ["study drug", "Week 4"]}\n```'
        data = {"choices": [{"message": {"content": content}}], "usage": {"prompt_tokens": 90, "completion_tokens": 15}}
        raw = json.dumps(data).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, *args):
        pass

class FakeSSE(BaseHTTPRequestHandler):
    """A server that streams its answer, as vLLM, llama.cpp and Ollama do with "stream": true."""
    content = '{"preserved_terms": ["study drug"]}'

    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        chunks = [self.content[:10], self.content[10:]]
        lines = [{"choices": [{"delta": {"content": c}}]} for c in chunks]
        lines.append({"choices": [], "usage": {"prompt_tokens": 50, "completion_tokens": 12}})
        body = "".join(f"data: {json.dumps(x)}\n\n" for x in lines) + "data: [DONE]\n\n"
        raw = body.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, *args):
        pass


class Passive(FakeSSE):
    content = '{"passive": ["The dose is to be lowered by the nurse."]}'


class LocalSLM(unittest.TestCase):
    def run_server(self, handler):
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return f"http://127.0.0.1:{server.server_port}/v1"

    def test_local_triage_parses_fenced_json(self):
        terms, rec = sa.LocalTriage(self.run_server(FakeSLM), "fake").triage("Give the study drug at Week 4.")
        self.assertEqual(terms, ["study drug", "Week 4"])
        self.assertEqual((rec["input"], rec["output"], rec["usd"]), (90, 15, 0.0))

    def test_local_triage_without_json_mode(self):
        handler = type("NoJsonMode", (FakeSLM,), {"reject_json_mode": True})
        terms, _ = sa.LocalTriage(self.run_server(handler), "fake").triage("Give the study drug at Week 4.")
        self.assertEqual(terms, ["study drug", "Week 4"])

    def test_only_local_urls(self):
        with self.assertRaises(ValueError):
            sa.LocalTriage("http://gpu-box:8000/v1", "fake")

    def test_streamed_answer_is_timed(self):
        terms, rec = sa.LocalTriage(self.run_server(FakeSSE), "fake").triage("Give the study drug.")
        self.assertEqual(terms, ["study drug"])
        self.assertEqual((rec["input"], rec["output"]), (50, 12))
        self.assertLessEqual(rec["ttft_s"], rec["latency_s"])
        self.assertIsNotNone(rec["tpot_s"])

    def test_grammar_model_adds_passive_errors(self):
        grammar = sa.LocalGrammar(self.run_server(Passive), "fake")
        scripted = sa.ScriptedModels()
        app = sa.build_graph(sa.Models(scripted, scripted, grammar=grammar), "mini", max_attempts=1)
        st = sa.run(app, "d", DOCS["dosing-note.txt"])
        self.assertEqual(st["status"], "needs_human_review")
        self.assertTrue(any(e.startswith('passive voice: "The dose is to be lowered') for e in st["errors"]))
        self.assertIn("local:fake", [c["model"] for c in st["calls"]])


class Demo(unittest.TestCase):
    def test_demo_runs_offline(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            lab10.main(["--engine", "mini"])
        text = out.getvalue()
        for expected in ["SAMPLE TEXT ONLY", "Step 4", "needs_human_review", "dropped (not in source)"]:
            self.assertIn(expected, text)

    def test_demo_prints_the_six_steps(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            lab10.main(["--engine", "mini"])
        text = out.getvalue()
        for expected in ["Step 1: model configuration (optimizing TTFT and TPOT)", "Step 2: graph state and structured schemas",
                         "Step 3: graph nodes", "Step 4: routing edges (circuit breaker logic)", "Step 5: compile the graph",
                         "Step 6: test run", "ttft_ms", "tpot_ms", "breaker open", "audit: Item 3",
                         "triage -> rewriter -> linter -> rewriter (retry 1) -> linter -> audit -> END"]:
            self.assertIn(expected, text)

    def test_pause_waits_between_steps(self):
        asked = []
        with mock.patch("builtins.input", side_effect=lambda prompt: asked.append(prompt) or ""), \
                contextlib.redirect_stdout(io.StringIO()):
            lab10.main(["--engine", "mini", "--pause"])
        self.assertEqual(asked, [f"\n[Press Enter for step {n}] " for n in range(2, 7)])

    def test_no_audit_runs_the_four_node_graph(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            lab10.main(["--engine", "mini", "--no-audit"])
        text = out.getvalue()
        self.assertIn("Nodes: triage, rewriter, linter, human_review.", text)
        self.assertIn("fasting-note.txt: triage -> rewriter -> linter -> END", text)

    def test_env_file_sets_only_known_keys(self):
        with tempfile.TemporaryDirectory() as d:
            env = Path(d) / ".env"
            env.write_text("LOCAL_SLM_MODEL=tiny\nPATH=/nowhere\n# comment\n", encoding="utf-8")
            old_path = os.environ.get("PATH")
            os.environ.pop("LOCAL_SLM_MODEL", None)
            try:
                lab10.load_env(env)
                self.assertEqual(os.environ.get("LOCAL_SLM_MODEL"), "tiny")
                self.assertEqual(os.environ.get("PATH"), old_path)
            finally:
                os.environ.pop("LOCAL_SLM_MODEL", None)


if __name__ == "__main__":
    unittest.main()
