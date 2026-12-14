"""Tests for the clinical STE rewriter agent (infer/ste_agent.py) and lab 10. Standard library only.
No network: the Claude path uses a fake client and the local path a fake server on 127.0.0.1.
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
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace

LABS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LABS))

import lab10_clinical_ste_agent as lab10  # noqa: E402
from infer import costs, ste_agent as sa, style  # noqa: E402
from solutions import lab10 as sol  # noqa: E402

DOCS = {name: (LABS / "lab10" / "samples" / name).read_text(encoding="utf-8") for name in lab10.DOCS}


def offline_app(engine="mini", max_attempts=sa.MAX_ATTEMPTS):
    models = sa.ScriptedModels()
    return sa.build_graph(sa.Models(models, models), engine, max_attempts)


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


def fake_reply(text, model, usage):
    return SimpleNamespace(stop_reason="end_turn", model=model, content=[SimpleNamespace(type="text", text=text)],
                           usage=SimpleNamespace(**usage))


class FakeMessages:
    def __init__(self, reply):
        self.reply, self.sent = reply, []

    def create(self, **kwargs):
        self.sent.append(kwargs)
        return self.reply


class Claude(unittest.TestCase):
    def setUp(self):
        usage = {"input_tokens": 120, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0, "output_tokens": 20}
        self.triage = FakeMessages(fake_reply(json.dumps({"preserved_terms": ["study drug"]}), "claude-haiku-5-5", usage))
        rewrite_usage = dict(usage, cache_read_input_tokens=1100)
        self.rewrite = FakeMessages(fake_reply("Give 2.5 mg of the study drug.", "claude-sonnet-5-5", rewrite_usage))
        client = SimpleNamespace(messages=self.triage, beta=SimpleNamespace(messages=self.rewrite))
        self.models = sa.ClaudeModels(client)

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


class Demo(unittest.TestCase):
    def test_demo_runs_offline(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            lab10.main(["--engine", "mini"])
        text = out.getvalue()
        for expected in ["SAMPLE TEXT ONLY", "Step 4", "needs_human_review", "dropped (not in source)"]:
            self.assertIn(expected, text)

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
