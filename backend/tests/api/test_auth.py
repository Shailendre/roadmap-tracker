"""T009: single-user allow-list over Supabase JWTs (D1, R5)."""

import uuid

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.api.errors import install_error_handling
from app.auth import Principal, TokenVerifier, require_principal
from tests.support.tokens import ALLOWED, ISSUER, StaticKeys, TokenFactory

tokens = TokenFactory()


def build() -> TestClient:
    app = FastAPI()
    install_error_handling(app)
    app.state.verifier = TokenVerifier(
        keys=StaticKeys(tokens.public_key), issuer=ISSUER, allowed_email=ALLOWED
    )

    @app.get("/api/probe")
    async def probe(p: Principal = Depends(require_principal)) -> dict[str, str]:  # noqa: B008
        return {"sub": str(p.auth_user_id)}

    return TestClient(app)


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_allowed_email_gets_200() -> None:
    sub = str(uuid.uuid4())
    r = build().get("/api/probe", headers=bearer(tokens.mint(sub=sub)))
    assert r.status_code == 200
    assert r.json() == {"sub": sub}


def test_email_match_ignores_case() -> None:
    r = build().get("/api/probe", headers=bearer(tokens.mint(email="Me@Example.COM")))
    assert r.status_code == 200


def test_another_email_gets_403() -> None:
    r = build().get("/api/probe", headers=bearer(tokens.mint(email="friend@example.com")))
    assert r.status_code == 403
    assert r.headers["content-type"].startswith("application/problem+json")


def test_missing_email_claim_gets_403() -> None:
    r = build().get("/api/probe", headers=bearer(tokens.mint(email="")))
    assert r.status_code == 403


@pytest.mark.parametrize(
    "token",
    [
        tokens.mint(exp_in=-120),  # expired (beyond leeway)
        tokens.mint(key=ec.generate_private_key(ec.SECP256R1())),  # bad signature
        tokens.mint(aud="anon"),  # wrong audience
        tokens.mint(iss="https://evil.example/auth/v1"),  # wrong issuer
        jwt.encode({"sub": "x", "email": ALLOWED}, "s" * 32, algorithm="HS256"),  # alg swap
        "not-a-jwt",
    ],
    ids=["expired", "bad-signature", "wrong-aud", "wrong-iss", "hs256", "garbage"],
)
def test_bad_tokens_get_401(token: str) -> None:
    r = build().get("/api/probe", headers=bearer(token))
    assert r.status_code == 401
    assert r.headers["www-authenticate"] == "Bearer"


def test_no_token_gets_401() -> None:
    r = build().get("/api/probe")
    assert r.status_code == 401
