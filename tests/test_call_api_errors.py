"""Offline unit tests for API error classification and retry behavior in pipeline/transcribe.py.

No API key and no live Gemini API calls: all client calls are mocked.
"""

from types import SimpleNamespace

import pytest

import transcribe


class _FakeAPIError(Exception):
    """Minimal exception mimicking google.genai.errors.APIError."""

    def __init__(self, message: str, code: int | None = None):
        super().__init__(message)
        if code is not None:
            self.code = code


class _FakeClient:
    """Mock genai client whose models.generate_content raises or returns responses."""

    def __init__(self, side_effects):
        self._effects = list(side_effects)
        self.calls = 0
        self.models = SimpleNamespace(generate_content=self._generate_content)

    def _generate_content(self, **kwargs):
        self.calls += 1
        effect = self._effects[min(self.calls - 1, len(self._effects) - 1)]
        if isinstance(effect, Exception):
            raise effect
        return effect


@pytest.mark.parametrize(
    "exc",
    [
        _FakeAPIError(
            "401 UNAUTHENTICATED. API keys are not supported by this API. "
            "URL: https://generativelanguage.googleapis.com/v1beta/models/gemini:generateContent",
            code=401,
        ),
        _FakeAPIError(
            "403 PERMISSION_DENIED on generateContent: API key expired",
            code=403,
        ),
        _FakeAPIError(
            "400 INVALID_ARGUMENT in generateContent: invalid image bytes",
            code=400,
        ),
        # Also without .code attribute, where only the message carries the status
        RuntimeError(
            "401 UNAUTHENTICATED calling https://generativelanguage.googleapis.com/v1beta/models/x:generateContent"
        ),
        RuntimeError("403 PERMISSION_DENIED in generateContent"),
        RuntimeError("400 INVALID_ARGUMENT in generateContent"),
    ],
)
def test_non_retryable_client_errors_fail_fast_with_real_message(monkeypatch, capsys, exc):
    """401/403/400 errors mentioning generateContent must NOT match 'rate' or retry."""
    sleeps = []
    monkeypatch.setattr(transcribe.time, "sleep", lambda s: sleeps.append(s))
    client = _FakeClient([exc])

    if str(exc).startswith("400"):
        assert transcribe._call_api(client, ["prompt"], "o_szd.9999") == (None, False)
    else:
        # The key is refused for every object, which has to end the batch.
        with pytest.raises(transcribe.ApiRefusedError):
            transcribe._call_api(client, ["prompt"], "o_szd.9999")
    assert client.calls == 1
    assert sleeps == []
    out = capsys.readouterr().out
    assert "RATE LIMIT" not in out
    assert str(exc) in out


@pytest.mark.parametrize(
    "exc",
    [
        _FakeAPIError("429 RESOURCE_EXHAUSTED: quota exceeded on generateContent", code=429),
        RuntimeError("429 Too Many Requests"),
        RuntimeError("RESOURCE_EXHAUSTED for project"),
        RuntimeError("Rate limit exceeded, please retry"),
        RuntimeError("Quota exceeded for metric"),
        RuntimeError("503 UNAVAILABLE: model overloaded"),
        _FakeAPIError("503 Service Unavailable", code=503),
        RuntimeError("504 DEADLINE_EXCEEDED"),
        TimeoutError("request timed out"),
        _FakeAPIError("500 INTERNAL", code=500),
        ConnectionResetError("connection reset"),
    ],
)
def test_transient_errors_retry_and_succeed_on_recovery(monkeypatch, exc):
    """Transient 429/503/quota/timeout/deadline errors retry with backoff and succeed."""
    sleeps = []
    monkeypatch.setattr(transcribe.time, "sleep", lambda s: sleeps.append(s))
    ok_resp = SimpleNamespace(text='{"pages": []}')
    client = _FakeClient([exc, ok_resp])

    text, ok = transcribe._call_api(client, ["prompt"], "o_szd.9999")

    assert ok is True
    assert text == '{"pages": []}'
    assert client.calls == 2
    assert sleeps == [5]


def test_transient_error_exhausting_retries_reports_last_error(monkeypatch, capsys):
    """After 4 failed transient attempts, _call_api returns (None, False) and logs the cause."""
    sleeps = []
    monkeypatch.setattr(transcribe.time, "sleep", lambda s: sleeps.append(s))
    exc = _FakeAPIError("503 UNAVAILABLE: backend overloaded", code=503)
    client = _FakeClient([exc])

    text, ok = transcribe._call_api(client, ["prompt"], "o_szd.9999")

    assert ok is False
    assert text is None
    assert client.calls == 4
    assert sleeps == [5, 10, 20, 40]
    out = capsys.readouterr().out
    assert "503" in out or "UNAVAILABLE" in out
