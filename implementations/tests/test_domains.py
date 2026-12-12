"""Runs every domain's eval cases with the offline mock model. No API key needed."""

import io
import unittest
from contextlib import redirect_stdout

from domains import NAMES, load
from run import run_evals


class DomainEvalTests(unittest.TestCase):
    def test_all_domains_pass_their_evals(self):
        for name in NAMES:
            with self.subTest(domain=name):
                with redirect_stdout(io.StringIO()) as out:
                    failures = run_evals(name, mock=True)
                self.assertEqual(failures, 0, out.getvalue())

    def test_every_domain_is_complete(self):
        for name in NAMES:
            d = load(name)
            with self.subTest(domain=name):
                self.assertTrue(d.tools and d.intents and d.demo and d.evals and d.faq)
                levels = {t.level for t in d.tools}
                self.assertTrue(levels - {"L0"}, "each domain should have at least one write tool")


if __name__ == "__main__":
    unittest.main()
