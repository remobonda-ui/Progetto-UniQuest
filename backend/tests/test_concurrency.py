import asyncio
from collections import Counter

import httpx
import pytest

from app import database
from app.main import app
from app.models import User
from app.security import create_access_token, hash_password

USERS = 100
PASSWORD = "Password123!"


@pytest.fixture
def users(client, db, monkeypatch):
    # Se il blocco si ripresenta, il test fallisce in pochi secondi invece che in 30.
    monkeypatch.setattr(database.engine.pool, "_timeout", 5)
    # Un semaforo resta legato al primo event loop in cui qualcuno aspetta: ne serve uno per test.
    monkeypatch.setattr(
        database,
        "db_slots",
        asyncio.Semaphore(database.POOL_SIZE + database.MAX_OVERFLOW),
    )

    hashed = hash_password(PASSWORD)
    rows = [
        User(username=f"utente{i}", email=f"utente{i}@example.com", password_hash=hashed)
        for i in range(USERS)
    ]
    db.add_all(rows)
    db.commit()
    data = [(user.id, user.email) for user in rows]
    db.close()
    return data


def send_together(requests: list[dict]) -> Counter:
    async def run():
        transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:
            responses = await asyncio.gather(*(http.request(**request) for request in requests))
        return Counter(response.status_code for response in responses)

    return asyncio.run(run())


def test_100_utenti_leggono_gli_esami_insieme(users):
    statuses = send_together([
        {
            "method": "GET",
            "url": "/api/exams",
            "headers": {"Cookie": f"access_token={create_access_token(user_id)}"},
        }
        for user_id, _ in users
    ])

    assert statuses == {200: USERS}


def test_100_utenti_fanno_login_insieme(users):
    statuses = send_together([
        {
            "method": "POST",
            "url": "/api/auth/login",
            "json": {"email": email, "password": PASSWORD},
        }
        for _, email in users
    ])

    assert statuses == {200: USERS}
