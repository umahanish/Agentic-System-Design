"""Lab 3 (step 07): authentication and authorization. Authentication asks "is this token real and
meant for us?". Authorization asks "may this person do this, to this, now?". Deny by default."""


def token_valid(claims: dict, now: int, issuer: str, audience: str, leeway: int = 60) -> tuple:
    """Check the claims of a token whose signature a library already verified.
    Return (True, "ok") or (False, reason), checking in this order:
      "issuer"        iss is not the expected issuer
      "audience"      aud (a string or a list) does not contain the audience
      "expired"       exp <= now - leeway
      "not-yet-valid" nbf (if present) > now + leeway
    Example: token_valid({"iss": "i", "aud": "a", "exp": 200}, 100, "i", "a") -> (True, "ok")"""
    if claims.get("iss") != issuer:
        return (False, "issuer")
    aud = claims.get("aud", [])
    if audience not in ([aud] if isinstance(aud, str) else aud):
        return (False, "audience")
    if claims.get("exp", 0) <= now - leeway:
        return (False, "expired")
    if claims.get("nbf", now) > now + leeway:
        return (False, "not-yet-valid")
    return (True, "ok")


def scopes(claims: dict) -> set:
    """The token's scopes: "scope" as a space-separated string, or "scp" as a list (Entra ID style).
    Example: scopes({"scope": "agent:chat payments:write"}) -> {"agent:chat", "payments:write"}"""
    if isinstance(claims.get("scope"), str):
        return set(claims["scope"].split())
    return set(claims.get("scp", []))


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
    rule = policy.get(action)
    if rule is None:
        return "deny:unknown-action"
    if rule["scope"] not in scopes(claims):
        return "deny:scope"
    if rule.get("own_only") and claims.get("sub") != owner:
        return "deny:not-owner"
    if rule.get("limit") is not None and amount > rule["limit"]:
        return "deny:limit"
    if rule.get("mfa") and "mfa" not in claims.get("amr", []):
        return "step-up"
    return "allow"
