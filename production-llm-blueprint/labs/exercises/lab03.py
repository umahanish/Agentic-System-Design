"""Exercise for lab 3 (step 07): authentication and authorization. Authentication asks "is this token real and
meant for us?". Authorization asks "may this person do this, to this, now?". Deny by default."""


def token_valid(claims: dict, now: int, issuer: str, audience: str, leeway: int = 60) -> tuple:
    """Check the claims of a token whose signature a library already verified.
    Return (True, "ok") or (False, reason), checking in this order:
      "issuer"        iss is not the expected issuer
      "audience"      aud (a string or a list) does not contain the audience
      "expired"       exp <= now - leeway
      "not-yet-valid" nbf (if present) > now + leeway
    Example: token_valid({"iss": "i", "aud": "a", "exp": 200}, 100, "i", "a") -> (True, "ok")"""
    raise NotImplementedError("TODO: write token_valid()")


def scopes(claims: dict) -> set:
    """The token's scopes: "scope" as a space-separated string, or "scp" as a list (Entra ID style).
    Example: scopes({"scope": "agent:chat payments:write"}) -> {"agent:chat", "payments:write"}"""
    raise NotImplementedError("TODO: write scopes()")


def authorize(claims: dict, action: str, owner: str, amount: float, policy: dict) -> str:
    """Decide one tool call. policy maps action -> {"scope", "own_only", "mfa", "limit"}.
    Return the first that applies, in this order:
      "deny:unknown-action"  the action is not in the policy (deny by default)
      "deny:scope"           the token lacks the action's scope
      "deny:not-owner"       own_only and claims["sub"] != owner
      "deny:limit"           amount > limit (when a limit is set)
      "step-up"              mfa is required and "mfa" is not in claims["amr"]: ask for a second factor
      "allow"
    Example: authorize({"sub": "u1", "scope": "accounts:read"}, "read_balance", "u1", 0,
             {"read_balance": {"scope": "accounts:read", "own_only": True}}) -> "allow" """
    raise NotImplementedError("TODO: write authorize()")
