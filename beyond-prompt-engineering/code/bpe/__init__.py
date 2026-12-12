"""Shared helpers for the Beyond Prompt Engineering course demos.

Everything here runs with the Python standard library only. The `anthropic`
package is needed only when you run a demo against the real Claude API
(without --mock).
"""

from pathlib import Path

CODE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = CODE_DIR / "data"
KB_DIR = DATA_DIR / "kb"
