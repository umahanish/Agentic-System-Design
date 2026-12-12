"""Tests for the production features: token checks, rate limits and the HTTP server."""

import base64
import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from unittest import mock

from agentcore.auth import AuthError, AuthSettings, JwksCache, TokenVerifier, make_dev_token
from agentcore.ratelimit import DailyBudget, InflightLimiter, TokenBucket

SECRET = "x" * 40


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def hs_verifier(**kw) -> TokenVerifier:
    return TokenVerifier(AuthSettings(mode="hs256", hs256_secret=SECRET, issuer="http://localhost/dev", **kw))


class TokenTests(unittest.TestCase):
    def test_valid_token(self):
        p = hs_verifier().verify("Bearer " + make_dev_token(SECRET, "u-1", tenant="acme"))
        self.assertEqual((p.user_id, p.tenant), ("u-1", "acme"))

    def test_rejections(self):
        v = hs_verifier()
        cases = {
            "missing": None,
            "bad signature": "Bearer " + make_dev_token("y" * 40, "u-1"),
            "expired": "Bearer " + make_dev_token(SECRET, "u-1", ttl_s=-120),
            "wrong audience": "Bearer " + make_dev_token(SECRET, "u-1", audience="other-api"),
            "wrong issuer": "Bearer " + make_dev_token(SECRET, "u-1", issuer="https://evil.example"),
            "garbage": "Bearer not.a.token",
        }
        for name, header in cases.items():
            with self.subTest(name):
                with self.assertRaises(AuthError) as ctx:
                    v.verify(header)
                self.assertEqual(ctx.exception.status, 401)

    def test_missing_scope_is_403(self):
        with self.assertRaises(AuthError) as ctx:
            hs_verifier().verify("Bearer " + make_dev_token(SECRET, "u-1", scope="profile"))
        self.assertEqual(ctx.exception.status, 403)

    def test_alg_none_is_rejected(self):
        h = b64url(json.dumps({"alg": "none"}).encode())
        p = b64url(json.dumps({"sub": "x", "aud": "agent-api", "exp": time.time() + 60}).encode())
        with self.assertRaises(AuthError):
            hs_verifier().verify(f"Bearer {h}.{p}.")

    def test_weak_secret_refused(self):
        with self.assertRaises(ValueError):
            TokenVerifier(AuthSettings(mode="hs256", hs256_secret="short"))

    @unittest.skipUnless(shutil.which("openssl"), "openssl not installed")
    def test_rs256_with_jwks(self):
        with tempfile.TemporaryDirectory() as d:
            key = os.path.join(d, "k.pem")
            subprocess.run(["openssl", "genrsa", "-out", key, "2048"], check=True, capture_output=True)
            mod = subprocess.run(["openssl", "rsa", "-in", key, "-noout", "-modulus"], check=True,
                                 capture_output=True, text=True).stdout.strip().split("=")[1]
            now = int(time.time())
            h = b64url(json.dumps({"alg": "RS256", "kid": "k1"}).encode())
            p = b64url(json.dumps({"iss": "https://idp.example", "aud": "agent-api", "sub": "u-9",
                                   "scope": "agent:chat", "iat": now, "exp": now + 300}).encode())
            msg = os.path.join(d, "m")
            with open(msg, "w") as f:
                f.write(f"{h}.{p}")
            sig = subprocess.run(["openssl", "dgst", "-sha256", "-sign", key, msg], check=True,
                                 capture_output=True).stdout
        jwks = JwksCache("unused")
        jwks._keys, jwks._fetched = {"k1": (int(mod, 16), 65537)}, time.time()
        v = TokenVerifier(AuthSettings(mode="jwks", issuer="https://idp.example", jwks_url="unused"), jwks)
        self.assertEqual(v.verify(f"Bearer {h}.{p}.{b64url(sig)}").user_id, "u-9")
        tampered = b64url(json.dumps({"iss": "https://idp.example", "aud": "agent-api", "sub": "admin",
                                      "scope": "agent:chat", "iat": now, "exp": now + 300}).encode())
        with self.assertRaises(AuthError):
            v.verify(f"Bearer {h}.{tampered}.{b64url(sig)}")


class LimitTests(unittest.TestCase):
    def test_token_bucket(self):
        b = TokenBucket(rate_per_minute=60, capacity=2)
        self.assertTrue(b.take("u", now=0)[0])
        self.assertTrue(b.take("u", now=0)[0])
        allowed, wait = b.take("u", now=0)
        self.assertFalse(allowed)
        self.assertAlmostEqual(wait, 1.0, places=3)
        self.assertTrue(b.take("u", now=1.0)[0])      # refilled after one second
        self.assertTrue(b.take("other", now=0)[0])    # each user has their own bucket

    def test_daily_budget_and_inflight(self):
        budget = DailyBudget(100)
        budget.spend("u", 90)
        self.assertEqual(budget.remaining("u"), 10)
        limiter = InflightLimiter(1)
        self.assertTrue(limiter.try_enter())
        self.assertFalse(limiter.try_enter())
        limiter.leave()
        self.assertTrue(limiter.try_enter())


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = {"AUTH_MODE": "hs256", "AUTH_HS256_SECRET": SECRET, "AUTH_ISSUER": "http://localhost/dev",
               "RATE_LIMIT_PER_MINUTE": "60", "RATE_LIMIT_BURST": "3"}
        with mock.patch.dict(os.environ, env):
            import server
            from run import build
            agent = build("banking", True, "deny", None)
            cls.app = server.App(agent)
            cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.make_handler(cls.app))
        cls.base = f"http://127.0.0.1:{cls.httpd.server_address[1]}"
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()

    def call(self, path, body=None, token=None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.base + path, data=data)
        if token:
            req.add_header("Authorization", f"Bearer {token}")
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status, r.read().decode(), dict(r.headers)
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode(), dict(e.headers)

    def test_flow(self):
        self.assertEqual(self.call("/healthz")[0], 200)
        self.assertEqual(self.call("/readyz")[0], 200)
        msg = {"session_id": "s1", "message": "What's my balance?"}
        self.assertEqual(self.call("/chat", msg)[0], 401)
        token = make_dev_token(SECRET, "student-7")
        code, body, headers = self.call("/chat", msg, token)
        self.assertEqual(code, 200)
        self.assertIn("****8811", json.loads(body)["text"])
        self.assertIn("X-Request-ID", headers)
        codes = [self.call("/chat", msg, token)[0] for _ in range(4)]
        self.assertIn(429, codes)                     # burst of 3 per user
        other = make_dev_token(SECRET, "student-8")
        self.assertEqual(self.call("/chat", msg, other)[0], 200)   # other users are not affected
        metrics = self.call("/metrics")[1]
        self.assertIn('agent_requests_total{domain="banking",code="429",status="rate_limited"}', metrics)
        self.assertIn("agent_inflight_requests", metrics)

    def test_draining_fails_readiness(self):
        self.app.draining = True
        try:
            self.assertEqual(self.call("/readyz")[0], 503)
        finally:
            self.app.draining = False


if __name__ == "__main__":
    unittest.main()
