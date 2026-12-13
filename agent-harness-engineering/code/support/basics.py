"""Stand-ins so early labs can run before later labs are built."""

from __future__ import annotations

from contextlib import contextmanager


class Decision:
    def __init__(self, behavior: str, reason: str = "", source: str = ""):
        self.behavior, self.reason, self.source = behavior, reason, source

    @property
    def allowed(self) -> bool:
        return self.behavior == "allow"

    def __repr__(self):
        return f"Decision({self.behavior!r}, {self.reason!r}, source={self.source!r})"


class UnsafeAllowAll:
    """A permission policy that allows every tool call.

    Only for Labs 1 and 2, before you build the real gate in Lab 3. The name is
    a reminder: never ship a harness with this.
    """

    def check(self, tool_name, tool_input, read_only=False):
        return Decision("allow", "no permission gate yet (Labs 1-2 only)", "unsafe_allow_all")


class _NullSpan:
    id = None

    def set(self, **attrs):
        pass  # no tracer yet, so attributes are dropped on purpose


class NullTracer:
    """Does nothing. The harness uses it until you build the tracer in Lab 7."""

    @contextmanager
    def span(self, name, kind="internal", **attrs):
        yield _NullSpan()
