"""Test-only JWT minting with a local ES256 key (Supabase signs with ES256 + JWKS)."""

import time
import uuid
from typing import Any

import jwt
from cryptography.hazmat.primitives.asymmetric import ec

ISSUER = "http://127.0.0.1:54321/auth/v1"
ALLOWED = "me@example.com"


class TokenFactory:
    def __init__(self) -> None:
        self.private_key = ec.generate_private_key(ec.SECP256R1())
        self.public_key = self.private_key.public_key()

    def mint(
        self,
        *,
        email: str = ALLOWED,
        sub: str | None = None,
        exp_in: int = 3600,
        aud: str = "authenticated",
        iss: str = ISSUER,
        key: Any = None,
        **extra: Any,
    ) -> str:
        now = int(time.time())
        claims = {
            "sub": sub or str(uuid.uuid4()),
            "email": email,
            "aud": aud,
            "iss": iss,
            "iat": now,
            "exp": now + exp_in,
            "role": "authenticated",
            **extra,
        }
        return jwt.encode(claims, key or self.private_key, algorithm="ES256", headers={"kid": "k1"})


class StaticKeys:
    def __init__(self, public_key: Any) -> None:
        self.public_key = public_key

    async def key_for(self, token: str) -> Any:
        return self.public_key
