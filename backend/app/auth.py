"""T010: Supabase JWT verification + single-user allow-list (D1, R5).

- Tokens are verified against Supabase's JWKS (asymmetric only: ES256/RS256), with
  `aud`, `iss` and `exp` required. Any failure → 401 with `WWW-Authenticate: Bearer`.
- A valid token whose email is not the allowed one → 403.
- The learner row is created on first login, keyed by the auth `sub`; the email is
  never stored (constitution IV).
"""

import asyncio
import uuid
from dataclasses import dataclass
from typing import Any, Protocol

import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.db.models import Learner
from app.db.repo import LearnerRepo

ALGORITHMS = ["ES256", "RS256"]  # never HS*: no shared secret in the app


@dataclass(frozen=True)
class Principal:
    auth_user_id: uuid.UUID


class KeySource(Protocol):
    async def key_for(self, token: str) -> Any: ...


class JwksKeys:
    """Fetches and caches Supabase's signing keys (`/auth/v1/.well-known/jwks.json`)."""

    def __init__(self, jwks_url: str) -> None:
        self._client = jwt.PyJWKClient(jwks_url, cache_keys=True, lifespan=3600, timeout=5)

    async def key_for(self, token: str) -> Any:
        # PyJWKClient is blocking (urllib); keys are cached, so this rarely hits the network.
        return (await asyncio.to_thread(self._client.get_signing_key_from_jwt, token)).key


class Unauthenticated(HTTPException):
    def __init__(self) -> None:
        super().__init__(401, "Sign in again", headers={"WWW-Authenticate": "Bearer"})


class TokenVerifier:
    def __init__(
        self,
        *,
        keys: KeySource,
        issuer: str,
        allowed_email: str,
        audience: str = "authenticated",
        leeway_s: int = 30,
    ) -> None:
        self._keys = keys
        self._issuer = issuer
        self._audience = audience
        self._allowed = allowed_email.strip().lower()
        self._leeway = leeway_s

    async def verify(self, token: str) -> Principal:
        try:
            if jwt.get_unverified_header(token).get("alg") not in ALGORITHMS:
                raise Unauthenticated
            claims = jwt.decode(
                token,
                await self._keys.key_for(token),
                algorithms=ALGORITHMS,
                audience=self._audience,
                issuer=self._issuer,
                leeway=self._leeway,
                options={"require": ["exp", "sub", "aud", "iss"]},
            )
            sub = uuid.UUID(claims["sub"])
        except (jwt.PyJWTError, ValueError) as exc:
            raise Unauthenticated from exc
        if str(claims.get("email") or "").strip().lower() != self._allowed:
            raise HTTPException(403, "This app is private")
        return Principal(auth_user_id=sub)


_bearer = HTTPBearer(auto_error=False)


async def require_principal(
    request: Request,
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),  # noqa: B008
) -> Principal:
    if creds is None or creds.scheme.lower() != "bearer":
        raise Unauthenticated
    verifier: TokenVerifier = request.app.state.verifier
    return await verifier.verify(creds.credentials)


async def current_learner(
    request: Request,
    principal: Principal = Depends(require_principal),  # noqa: B008
) -> Learner:
    """The signed-in learner; the row is created on first login."""
    async with request.app.state.sessionmaker() as session:
        learner = await LearnerRepo(session).get_or_create(principal.auth_user_id)
        await session.commit()
    return learner
