from fastapi.testclient import TestClient
import httpx

from app.main import create_app, render_answer
from tests.benchmark import evaluate


def test_regression_set(monkeypatch):
    monkeypatch.delenv("LLM_MODEL", raising=False)
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    result = evaluate()
    assert result["total"] == 50
    assert result["correct_with_source"] == 40, result["mistakes"]
    assert result["correct_abstentions"] == 10, result["mistakes"]


def test_input_boundary_and_missing_source():
    with TestClient(create_app()) as client:
        assert client.post("/ask", json={"question": "  "}).status_code == 422
        assert client.post("/ask", json={"question": "а" * 601}).status_code == 422
        assert client.get("/sources/unknown").status_code == 404


def test_model_adapter_falls_back_when_evidence_does_not_match(monkeypatch):
    monkeypatch.setenv("LLM_MODEL", "test-model")
    monkeypatch.setenv("LLM_API_KEY", "test-value")
    excerpt = "Журналы аудита хранятся 180 дней."
    reply = {"choices": [{"message": {"content": '{"answer":"Не подтверждено","evidence":"другой текст"}'}}]}
    monkeypatch.setattr(httpx, "post", lambda *a, **kw: httpx.Response(
        200, json=reply, request=httpx.Request("POST", "https://example.test/chat")))
    assert render_answer("Как долго хранятся журналы?", excerpt) == excerpt
