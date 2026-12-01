"""Limitation de débit : pure, sans DB ni Docker."""

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from api import auth, ratelimit


def _client(max_calls=2, window=60):
    app = FastAPI()

    @app.post("/x", dependencies=[Depends(ratelimit.rate_limit("t", max_calls, window))])
    def x():
        return {"ok": True}

    user = {"id": "u1"}
    app.dependency_overrides[auth.require_user] = lambda: user["id"]
    return TestClient(app), user


def test_blocks_after_max_calls_with_retry_after():
    client, _ = _client(max_calls=2)
    assert client.post("/x").status_code == 200
    assert client.post("/x").status_code == 200
    blocked = client.post("/x")
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) >= 1


def test_limit_is_per_user():
    client, user = _client(max_calls=1)
    assert client.post("/x").status_code == 200
    assert client.post("/x").status_code == 429
    user["id"] = "u2"
    assert client.post("/x").status_code == 200


def test_window_slides(monkeypatch):
    client, _ = _client(max_calls=1, window=60)
    now = [1000.0]
    monkeypatch.setattr(ratelimit.time, "monotonic", lambda: now[0])
    assert client.post("/x").status_code == 200
    assert client.post("/x").status_code == 429
    now[0] += 61
    assert client.post("/x").status_code == 200
