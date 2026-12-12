"""Access-token checks for the agent API (OAuth 2.0 bearer tokens, JWT format).

Who does what in production (see 00-reference-architecture/05-production-readiness.md):

  Identity provider (Entra ID, Okta, Auth0, Keycloak, Cognito...)
      signs the user in (SSO, MFA, passkeys) with OpenID Connect and issues tokens.
  API gateway (Envoy Gateway, Kong, cloud API gateway)
      checks every token first and rejects bad ones before they reach a pod.
  This module
      checks the token again inside the service (defence in depth), and turns the
      claims into a Principal: who the user is, which tenant, which scopes.

Two modes, chosen with AUTH_MODE:

  hs256  a shared secret. Only for local development and tests (make_dev_token).
  jwks   RS256 tokens from a real identity provider, checked with its public keys
         (the JWKS URL from the provider's OpenID configuration).

The RS256 check below uses only the standard library so the starter stays
dependency-free and students can read every step. In a real service, use a
maintained library such as PyJWT or Authlib instead of hand-written crypto.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import threading
import time
import urllib.request
from dataclasses import dataclass, field
from typing import Any


class AuthError(Exception):
    """The request must be rejected with 401 (bad token) or 403 (missing scope)."""

    def __init__(self, message: str, status: int = 401):
        super().__init__(message)
        self.status = status


@dataclass
class Principal:
    user_id: str                       # the token's "sub": stable id from the identity provider
    tenant: str = ""                   # which customer organisation (for per-tenant limits)
    scopes: set[str] = field(default_factory=set)
    claims: dict[str, Any] = field(default_factory=dict)


@dataclass
class AuthSettings:
    mode: str = field(default_factory=lambda: os.getenv("AUTH_MODE", "none"))          # none, hs256, jwks
    issuer: str = field(default_factory=lambda: os.getenv("AUTH_ISSUER", ""))
    audience: str = field(default_factory=lambda: os.getenv("AUTH_AUDIENCE", "agent-api"))
    jwks_url: str = field(default_factory=lambda: os.getenv("AUTH_JWKS_URL", ""))
    hs256_secret: str = field(default_factory=lambda: os.getenv("AUTH_HS256_SECRET", ""))
    required_scope: str = field(default_factory=lambda: os.getenv("AUTH_REQUIRED_SCOPE", "agent:chat"))
    leeway_s: int = field(default_factory=lambda: int(os.getenv("AUTH_LEEWAY_SECONDS", "30")))
    max_token_age_s: int = field(default_factory=lambda: int(os.getenv("AUTH_MAX_TOKEN_AGE_SECONDS", "3600")))


def _b64url_decode(part: str) -> bytes:
    return base64.urlsafe_b64decode(part + "=" * (-len(part) % 4))


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


# DER prefix of the SHA-256 DigestInfo used by RSASSA-PKCS1-v1_5 (RFC 8017, section 9.2).
_SHA256_DIGEST_INFO = bytes.fromhex("3031300d060960864801650304020105000420")


def _rsa_pkcs1_sha256_verify(n: int, e: int, message: bytes, signature: bytes) -> bool:
    k = (n.bit_length() + 7) // 8
    if len(signature) != k:
        return False
    em = pow(int.from_bytes(signature, "big"), e, n).to_bytes(k, "big")
    t = _SHA256_DIGEST_INFO + hashlib.sha256(message).digest()
    expected = b"\x00\x01" + b"\xff" * (k - len(t) - 3) + b"\x00" + t
    return hmac.compare_digest(em, expected)


class JwksCache:
    """Fetches the identity provider's public keys and caches them, refreshing on an unknown key id."""

    def __init__(self, url: str, ttl_s: int = 600):
        self.url, self.ttl_s = url, ttl_s
        self._keys: dict[str, tuple[int, int]] = {}
        self._fetched = 0.0
        self._lock = threading.Lock()

    def _refresh(self) -> None:
        with urllib.request.urlopen(self.url, timeout=5) as resp:  # noqa: S310 (URL comes from config)
            data = json.load(resp)
        keys = {}
        for k in data.get("keys", []):
            if k.get("kty") == "RSA" and k.get("use", "sig") == "sig":
                keys[k.get("kid", "")] = (int.from_bytes(_b64url_decode(k["n"]), "big"),
                                          int.from_bytes(_b64url_decode(k["e"]), "big"))
        self._keys, self._fetched = keys, time.time()

    def get(self, kid: str) -> tuple[int, int]:
        with self._lock:
            if kid not in self._keys or time.time() - self._fetched > self.ttl_s:
                self._refresh()  # key rotation: the provider published a new key
            if kid not in self._keys:
                raise AuthError("unknown signing key")
            return self._keys[kid]


class TokenVerifier:
    def __init__(self, settings: AuthSettings | None = None, jwks: JwksCache | None = None):
        self.s = settings or AuthSettings()
        if self.s.mode not in {"none", "hs256", "jwks"}:
            raise ValueError("AUTH_MODE must be none, hs256 or jwks")
        if self.s.mode == "hs256" and len(self.s.hs256_secret) < 32:
            raise ValueError("AUTH_HS256_SECRET must be at least 32 characters")
        if self.s.mode == "jwks" and not (self.s.jwks_url and self.s.issuer):
            raise ValueError("AUTH_JWKS_URL and AUTH_ISSUER are required when AUTH_MODE=jwks")
        self.jwks = jwks or (JwksCache(self.s.jwks_url) if self.s.mode == "jwks" else None)

    @property
    def enabled(self) -> bool:
        return self.s.mode != "none"

    def verify(self, authorization_header: str | None) -> Principal:
        if not self.enabled:
            return Principal(user_id="anonymous", scopes={self.s.required_scope})
        if not authorization_header or not authorization_header.startswith("Bearer "):
            raise AuthError("missing bearer token")
        token = authorization_header[len("Bearer "):].strip()
        try:
            header_b64, payload_b64, sig_b64 = token.split(".")
            header = json.loads(_b64url_decode(header_b64))
            claims = json.loads(_b64url_decode(payload_b64))
            signature = _b64url_decode(sig_b64)
        except (ValueError, json.JSONDecodeError):
            raise AuthError("malformed token") from None
        signing_input = f"{header_b64}.{payload_b64}".encode()

        # 1. Signature, with an allow-list of algorithms. Never accept "none" or let the token choose.
        alg = header.get("alg")
        if self.s.mode == "hs256":
            if alg != "HS256":
                raise AuthError("unexpected algorithm")
            good = hmac.new(self.s.hs256_secret.encode(), signing_input, hashlib.sha256).digest()
            if not hmac.compare_digest(good, signature):
                raise AuthError("bad signature")
        else:
            if alg != "RS256":
                raise AuthError("unexpected algorithm")
            n, e = self.jwks.get(header.get("kid", ""))
            if not _rsa_pkcs1_sha256_verify(n, e, signing_input, signature):
                raise AuthError("bad signature")

        # 2. Claims: time, issuer, audience, subject.
        now = time.time()
        if "exp" not in claims or now > claims["exp"] + self.s.leeway_s:
            raise AuthError("token expired")
        if "nbf" in claims and now < claims["nbf"] - self.s.leeway_s:
            raise AuthError("token not valid yet")
        if "iat" in claims and now - claims["iat"] > self.s.max_token_age_s + self.s.leeway_s:
            raise AuthError("token too old")
        if self.s.issuer and claims.get("iss") != self.s.issuer:
            raise AuthError("wrong issuer")
        aud = claims.get("aud")
        if self.s.audience not in (aud if isinstance(aud, list) else [aud]):
            raise AuthError("wrong audience")
        if not claims.get("sub"):
            raise AuthError("token has no subject")

        # 3. Authorization: the scope this API needs.
        scopes = set(str(claims.get("scope", "")).split()) | set(claims.get("scp", []) or [])
        if self.s.required_scope and self.s.required_scope not in scopes:
            raise AuthError(f"missing scope {self.s.required_scope}", 403)
        return Principal(user_id=str(claims["sub"]), tenant=str(claims.get("tenant", claims.get("tid", ""))),
                         scopes=scopes, claims=claims)


def make_dev_token(secret: str, sub: str, *, audience: str = "agent-api", issuer: str = "http://localhost/dev",
                   scope: str = "agent:chat", tenant: str = "demo", ttl_s: int = 900) -> str:
    """Make a short-lived HS256 token for local testing. Never use shared-secret tokens in production."""
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    claims = {"iss": issuer, "aud": audience, "sub": sub, "scope": scope, "tenant": tenant,
              "iat": now, "nbf": now, "exp": now + ttl_s}
    h = _b64url_encode(json.dumps(header, separators=(",", ":")).encode())
    p = _b64url_encode(json.dumps(claims, separators=(",", ":")).encode())
    sig = hmac.new(secret.encode(), f"{h}.{p}".encode(), hashlib.sha256).digest()
    return f"{h}.{p}.{_b64url_encode(sig)}"


if __name__ == "__main__":
    # python -m agentcore.auth <user-id>   prints a dev token signed with AUTH_HS256_SECRET
    import sys
    secret = os.getenv("AUTH_HS256_SECRET", "")
    if len(secret) < 32:
        sys.exit("set AUTH_HS256_SECRET (32+ characters) first")
    print(make_dev_token(secret, sys.argv[1] if len(sys.argv) > 1 else "student-1",
                         issuer=os.getenv("AUTH_ISSUER", "http://localhost/dev"),
                         audience=os.getenv("AUTH_AUDIENCE", "agent-api")))
