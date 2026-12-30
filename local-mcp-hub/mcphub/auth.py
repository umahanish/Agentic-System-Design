"""Sign-in for the hub: short-lived tokens, API keys and scopes. Standard library only.

Two kinds of credential, the same two a shared company platform usually offers:

* Apps (a release gate, a dashboard, an AI app) are *service accounts*. They swap a
  client id and secret for a token that lasts 15 minutes (OAuth 2.0 client credentials).
* AI clients that can only send a fixed header (Claude Code, Claude Desktop through a
  bridge) get an *API key*. It starts with ``hubk_`` and can be rotated at any time.

Both carry scopes such as ``sast:read``. The gateway checks them on every call.

Behind the gateway, each MCP server only accepts a 60-second *assertion* that the
gateway signs with a second key. So an app on the same laptop cannot skip the gateway
and call a server directly, and the app's own token never reaches the server
(the MCP specification forbids that kind of token passthrough).

The tokens are JWTs signed with HMAC-SHA256 (HS256). A company platform would use an
identity provider and RS256 or ES256 keys; the checks below are the same ones it makes.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from dataclasses import dataclass, field
from pathlib import Path

ISSUER = "local-mcp-hub"
GATEWAY_AUDIENCE = "local-mcp-hub-gateway"
API_KEY_PREFIX = "hubk_"
ALLOWED_ALGORITHMS = ("HS256",)   # an allow-list: "none" and every other algorithm are refused
CLOCK_LEEWAY_SECONDS = 30


class AuthError(Exception):
    """The credential is missing, malformed, expired or for someone else."""


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def jwt_encode(claims: dict, key: bytes) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    signing_input = f"{_b64url(json.dumps(header, separators=(',', ':')).encode())}." \
                    f"{_b64url(json.dumps(claims, separators=(',', ':')).encode())}"
    signature = hmac.new(key, signing_input.encode("ascii"), hashlib.sha256).digest()
    return f"{signing_input}.{_b64url(signature)}"


def jwt_decode(token: str, key: bytes, *, audience: str, issuer: str = ISSUER,
               now: float | None = None) -> dict:
    """Verify signature, algorithm, issuer, audience, expiry and not-before. Return the claims."""
    try:
        header_b64, claims_b64, signature_b64 = token.split(".")
        header = json.loads(_b64url_decode(header_b64))
        claims = json.loads(_b64url_decode(claims_b64))
        signature = _b64url_decode(signature_b64)
    except ValueError as exc:   # json.JSONDecodeError is a ValueError
        raise AuthError("malformed token") from exc
    if not isinstance(header, dict) or header.get("alg") not in ALLOWED_ALGORITHMS:
        raise AuthError("token algorithm not allowed")
    expected = hmac.new(key, f"{header_b64}.{claims_b64}".encode("ascii"), hashlib.sha256).digest()
    if not hmac.compare_digest(signature, expected):
        raise AuthError("bad token signature")
    if not isinstance(claims, dict):
        raise AuthError("malformed token claims")
    now = time.time() if now is None else now
    if claims.get("iss") != issuer:
        raise AuthError("wrong token issuer")
    if claims.get("aud") != audience:
        raise AuthError("token is for another audience")
    if not isinstance(claims.get("exp"), (int, float)) or now > claims["exp"] + CLOCK_LEEWAY_SECONDS:
        raise AuthError("token expired")
    if isinstance(claims.get("nbf"), (int, float)) and now + CLOCK_LEEWAY_SECONDS < claims["nbf"]:
        raise AuthError("token not valid yet")
    if not isinstance(claims.get("sub"), str) or not claims["sub"]:
        raise AuthError("token has no subject")
    return claims


def sha256_hex(text: str) -> str:
    # The secrets are 32 random bytes, so one SHA-256 is enough to store them safely.
    # Passwords that people choose need a slow hash such as PBKDF2 or Argon2 instead.
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def scope_list(value) -> list[str]:
    if isinstance(value, str):
        return [s for s in value.split() if s]
    return [s for s in (value or []) if isinstance(s, str) and s]


@dataclass(frozen=True)
class Identity:
    """Who is calling, and what they may do."""
    client: str
    scopes: frozenset = field(default_factory=frozenset)
    via: str = "token"   # "token", "api_key" or "assertion"

    def has(self, scope: str) -> bool:
        return scope in self.scopes

    def can_use_server(self, server: str) -> bool:
        return any(s.split(":", 1)[0] == server for s in self.scopes)


# ---------------------------------------------------------------- key store (.hub/keys.json)

@dataclass
class KeyStore:
    """Keys and secret hashes, kept in <hub home>/keys.json. Never commit this folder."""
    path: Path
    signing_key: bytes
    internal_key: bytes
    secret_hashes: dict   # client id -> sha256 of its secret (client secret or API key)

    @classmethod
    def load(cls, home: Path) -> "KeyStore":
        path = Path(home) / "keys.json"
        if not path.exists():
            raise FileNotFoundError(f"{path} not found. Run: python hub.py init")
        data = json.loads(path.read_text(encoding="utf-8"))
        return cls(path, bytes.fromhex(data["signing_key"]), bytes.fromhex(data["internal_key"]),
                   dict(data.get("secret_hashes", {})))

    @classmethod
    def create(cls, home: Path) -> "KeyStore":
        home = Path(home)
        home.mkdir(parents=True, exist_ok=True)
        store = cls(home / "keys.json", secrets.token_bytes(32), secrets.token_bytes(32), {})
        store.save()
        return store

    def save(self) -> None:
        data = {
            "note": "Local MCP hub keys. Keep this file private; delete it and run 'hub.py init' to start again.",
            "signing_key": self.signing_key.hex(),
            "internal_key": self.internal_key.hex(),
            "secret_hashes": self.secret_hashes,
        }
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        os.replace(tmp, self.path)
        _owner_only(self.path)

    def new_secret(self, client: str, kind: str) -> str:
        """Make a new secret for a client, store only its hash, and return the plain value once."""
        value = (API_KEY_PREFIX if kind == "api_key" else "hubs_") + secrets.token_urlsafe(32)
        self.secret_hashes[client] = sha256_hex(value)
        self.save()
        return value

    def check_secret(self, client: str, value: str) -> bool:
        stored = self.secret_hashes.get(client)
        return bool(stored) and hmac.compare_digest(stored, sha256_hex(value))

    def client_for_api_key(self, value: str) -> str | None:
        digest = sha256_hex(value)
        for client, stored in self.secret_hashes.items():
            if hmac.compare_digest(stored, digest):
                return client
        return None


def _owner_only(path: Path) -> None:
    """chmod 600 on Linux and macOS. On Windows the file inherits your user profile's permissions."""
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def write_credential(home: Path, client: str, secret: str) -> Path:
    folder = Path(home) / "credentials"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{client}.txt"
    path.write_text(secret + "\n", encoding="utf-8")
    _owner_only(path)
    return path


def read_credential(home: Path, client: str) -> str | None:
    path = Path(home) / "credentials" / f"{client}.txt"
    return path.read_text(encoding="utf-8").strip() if path.exists() else None


# ---------------------------------------------------------------- tokens

def issue_access_token(store: KeyStore, client: str, scopes, ttl_seconds: int) -> str:
    now = int(time.time())
    claims = {"iss": ISSUER, "aud": GATEWAY_AUDIENCE, "sub": client, "iat": now, "nbf": now,
              "exp": now + int(ttl_seconds), "scope": " ".join(sorted(scopes)),
              "jti": secrets.token_hex(8)}
    return jwt_encode(claims, store.signing_key)


def issue_assertion(internal_key: bytes, identity: Identity, server: str, request_id: str,
                    ttl_seconds: int = 60) -> str:
    """What the gateway sends to a server instead of the caller's own token."""
    now = int(time.time())
    claims = {"iss": ISSUER, "aud": f"mcp-server:{server}", "sub": identity.client, "iat": now,
              "nbf": now, "exp": now + ttl_seconds, "scope": " ".join(sorted(identity.scopes)),
              "rid": request_id}
    return jwt_encode(claims, internal_key)


def verify_assertion(internal_key: bytes, token: str, server: str) -> Identity:
    claims = jwt_decode(token, internal_key, audience=f"mcp-server:{server}")
    return Identity(claims["sub"], frozenset(scope_list(claims.get("scope"))), "assertion")
