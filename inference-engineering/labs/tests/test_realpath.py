"""Test the optional local-server path against a fake OpenAI-compatible server on localhost.
No model, no GPU and no network beyond 127.0.0.1."""

import contextlib
import io
import json
import sys
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from infer import realpath  # noqa: E402


class FakeServer(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        assert body["stream"] is True
        assert self.path.endswith("/chat/completions")
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        time.sleep(0.05)                     # "prefill"
        for word in ["A", " KV", " cache", " stores", " keys."]:
            chunk = {"choices": [{"delta": {"content": word}}]}
            self.wfile.write(f"data: {json.dumps(chunk)}\n\n".encode())
            self.wfile.flush()
            time.sleep(0.01)                 # "decode"
        self.wfile.write(b"data: [DONE]\n\n")

    def log_message(self, *args):
        pass


class RealPath(unittest.TestCase):
    def test_local_stream_is_timed(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), FakeServer)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            url = f"http://127.0.0.1:{server.server_port}/v1"
            with contextlib.redirect_stdout(io.StringIO()) as out:
                results = realpath.run_local(url, "fake-model", runs=1)
            r = results[0]
            self.assertEqual(r["output_tokens"], 5)
            self.assertGreaterEqual(r["ttft_s"], 0.04)
            self.assertGreater(r["tpot_s"], 0.005)
            self.assertIn("TTFT", out.getvalue())
        finally:
            server.shutdown()

    def test_only_local_servers(self):
        self.assertEqual(realpath.local_endpoint("http://localhost:8000/v1/"), "http://localhost:8000/v1/chat/completions")
        self.assertEqual(realpath.local_endpoint("http://[::1]:30000/v1"), "http://[::1]:30000/v1/chat/completions")
        for bad in ["http://169.254.169.254/latest", "http://gpu-box:8000/v1", "file:///etc/passwd",
                    "http://user:pw@localhost:8000/v1", "http://localhost:8000/v1?x=1"]:
            with self.assertRaises(ValueError, msg=bad):
                realpath.local_endpoint(bad)


if __name__ == "__main__":
    unittest.main()
