"""middleware/: code that runs at fixed points in every turn.

    before_turn(session, text)   -> text     before anything else (clean or check the message)
    before_tool(name, arguments)             before each tool call (raise to stop it)
    after_tool(name, result)     -> result   after each tool call (trim or clean the result)
    after_turn(session, answer)  -> answer   before the answer goes back (clean it, log it)

To add your own: write a class with any of these methods, and add it to default_stack().
"""

from __future__ import annotations


class Middleware:
    def before_turn(self, session_id: str, text: str) -> str:
        return text

    def before_tool(self, name: str, arguments: dict) -> None:
        return None

    def after_tool(self, name: str, result: str) -> str:
        return result

    def after_turn(self, session_id: str, answer: str) -> str:
        return answer


def default_stack() -> list[Middleware]:
    from middleware.limits import Limits
    from middleware.logger import TurnLogger
    from middleware.redact import RedactSecrets

    return [Limits(), RedactSecrets(), TurnLogger()]
