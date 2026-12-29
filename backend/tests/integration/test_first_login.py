"""T010: the learner row is created on first login, once, and holds no email."""

import uuid

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.api.errors import install_error_handling
from app.auth import TokenVerifier, current_learner
from app.db.models import Learner
from tests.support.tokens import ALLOWED, ISSUER, StaticKeys, TokenFactory

tokens = TokenFactory()


async def test_first_login_creates_one_learner(sessionmaker: async_sessionmaker) -> None:  # type: ignore[type-arg]
    app = FastAPI()
    install_error_handling(app)
    app.state.verifier = TokenVerifier(
        keys=StaticKeys(tokens.public_key), issuer=ISSUER, allowed_email=ALLOWED
    )
    app.state.sessionmaker = sessionmaker

    @app.get("/api/whoami")
    async def whoami(learner: Learner = Depends(current_learner)) -> dict[str, str]:  # noqa: B008
        return {"id": str(learner.id)}

    sub = str(uuid.uuid4())
    headers = {"Authorization": f"Bearer {tokens.mint(sub=sub)}"}
    with TestClient(app) as client:
        first = client.get("/api/whoami", headers=headers).json()["id"]
        second = client.get("/api/whoami", headers=headers).json()["id"]
    assert first == second

    async with sessionmaker() as s:
        rows = (await s.execute(text("SELECT auth_user_id::text FROM learner"))).scalars().all()
        cols = (
            await s.execute(
                text(
                    "SELECT column_name FROM information_schema.columns WHERE table_name='learner'"
                )
            )
        ).scalars()
    assert rows == [sub]
    assert not any("email" in c for c in cols)  # constitution IV
