"""Scholar backoff bound: 429 storm must not stall the pipeline."""

import time

import dev_discovery.sources.scholar as scholar


class _FakeResp:
    def __init__(self, status_code, payload=None):
        self.status_code = status_code
        self._payload = payload or {}

    def json(self):
        return self._payload


def test_all_429_returns_quickly_with_circuit_breaker(monkeypatch):
    """All-429 storm: discover returns [] fast and tries at most 2 keywords."""
    calls = []

    def fake_get(url, params=None, timeout=None, **kwargs):
        calls.append((url, dict(params or {})))
        return _FakeResp(429, {})

    monkeypatch.setattr(scholar.requests, "get", fake_get)

    start = time.monotonic()
    result = scholar.discover(limit=50)
    wall = time.monotonic() - start

    assert result == []
    assert wall < 20, f"took too long: {wall:.1f}s"
    # 3 retries per keyword -> at most 2 keywords == at most 6 HTTP calls.
    assert len(calls) <= 6, f"expected <=6 calls (2 keywords), got {len(calls)}"
    keywords = {c[1].get("query") for c in calls}
    assert len(keywords) <= 2, f"expected <=2 keywords, got {keywords}"


def test_success_on_first_try_returns_authors(monkeypatch):
    """Happy path still works: first keyword success returns authors."""

    def fake_get(url, params=None, timeout=None, **kwargs):
        if "/paper/search" in url:
            return _FakeResp(200, {"data": [{"title": "t", "authors": [{"authorId": "A1"}]}]})
        if "/author/" in url:
            return _FakeResp(
                200,
                {
                    "name": "Ada Lovelace",
                    "affiliation": "Test Univ",
                    "email": "ada@test.edu",
                    "homepage": "",
                    "citationCount": 1500,
                },
            )
        return _FakeResp(404, {})

    monkeypatch.setattr(scholar.requests, "get", fake_get)

    result = scholar.discover(limit=1)
    assert len(result) == 1
    assert result[0]["full_name"] == "Ada Lovelace"
    assert result[0]["email"] == "ada@test.edu"
