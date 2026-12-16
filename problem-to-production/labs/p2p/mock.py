"""Start the mock model server from ../../deploy/mock-llm/server.py inside this Python process."""

from __future__ import annotations

import importlib.util
from contextlib import contextmanager
from pathlib import Path

SERVER = Path(__file__).resolve().parents[2] / "deploy" / "mock-llm" / "server.py"
_spec = importlib.util.spec_from_file_location("p2p_mock_server", SERVER)
server = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(server)


@contextmanager
def running(**settings):
    """with running(latency_ms=20) as base_url: ...  A free port, stopped on exit."""
    httpd = server.serve(0, "127.0.0.1", **settings)
    try:
        yield f"http://127.0.0.1:{httpd.server_address[1]}", httpd.state
    finally:
        httpd.shutdown()
        httpd.server_close()
