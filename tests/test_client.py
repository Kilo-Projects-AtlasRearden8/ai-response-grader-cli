import json
import urllib.error
from unittest.mock import patch

from ai_response_grader_cli.client import ChatMessage, GradeResult, GraderClient, GraderError


class _FakeResponse:
    def __init__(self, payload: dict, status: int = 200):
        self._payload = payload
        self.status = status

    def read(self):
        return json.dumps(self._payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def _successful_chat(summary_json: str) -> dict:
    return {
        "choices": [{"message": {"role": "assistant", "content": summary_json}}],
        "model": "llama3",
    }


def _grade_report_json() -> str:
    return json.dumps(
        {
            "criteria": [
                {"name": "Accuracy", "score": 4, "max": 5, "reasoning": "Facts check out."},
                {"name": "Clarity", "score": 5, "max": 5, "reasoning": "Well organized."},
            ],
            "summary": "Solid response overall.",
        }
    )


def test_grade_returns_parsed_result():
    client = GraderClient(endpoint="http://localhost:11434", model="llama3")
    payload = _successful_chat(_grade_report_json())
    with patch("ai_response_grader_cli.client.urllib.request.urlopen", return_value=_FakeResponse(payload)):
        result = client.grade("The AI response text.")
    assert isinstance(result, GradeResult)
    assert result.total_score == 9.0
    assert result.max_total == 10.0
    assert result.percentage == 90.0
    assert result.passed is True
    assert result.summary == "Solid response overall."
    assert result.criteria[0] == {"name": "Accuracy", "score": 4.0, "max": 5.0, "reasoning": "Facts check out."}


def test_grade_sends_correct_payload():
    captured = {}

    def fake_urlopen(request, timeout=None):
        captured["url"] = request.full_url
        captured["method"] = request.method
        captured["body"] = json.loads(request.data)
        captured["headers"] = dict(request.header_items())
        return _FakeResponse(_successful_chat(_grade_report_json()))

    client = GraderClient(endpoint="http://localhost:11434", model="mistral")
    with patch("ai_response_grader_cli.client.urllib.request.urlopen", side_effect=fake_urlopen):
        client.grade("response", original_prompt="prompt", pass_threshold=70.0)

    assert captured["url"] == "http://localhost:11434/v1/chat/completions"
    assert captured["method"] == "POST"
    assert captured["body"]["model"] == "mistral"
    assert captured["body"]["stream"] is False
    joined = "\n".join(m["content"] for m in captured["body"]["messages"])
    assert "prompt" in joined
    assert "response" in joined
    assert "Accuracy" in joined
    ct = [v for k, v in captured["headers"].items() if k.lower() == "content-type"]
    assert ct and "application/json" in ct[0]


def test_grade_raises_on_connection_error():
    client = GraderClient(endpoint="http://localhost:9999")
    with patch(
        "ai_response_grader_cli.client.urllib.request.urlopen",
        side_effect=urllib.error.URLError("connection refused"),
    ):
        try:
            client.grade("text")
        except GraderError:
            return
    raise AssertionError("expected GraderError")


def test_grade_raises_on_bad_response_shape():
    client = GraderClient()
    with patch(
        "ai_response_grader_cli.client.urllib.request.urlopen",
        return_value=_FakeResponse({"not": "choices"}),
    ):
        try:
            client.grade("text")
        except GraderError:
            return
    raise AssertionError("expected GraderError")


def test_grade_raises_on_invalid_json():
    client = GraderClient()
    with patch(
        "ai_response_grader_cli.client.urllib.request.urlopen",
        return_value=_FakeResponse(_successful_chat("not json at all")),
    ):
        try:
            client.grade("text")
        except GraderError:
            return
    raise AssertionError("expected GraderError")


def test_grade_fails_below_threshold():
    client = GraderClient()
    report = json.dumps(
        {
            "criteria": [{"name": "Accuracy", "score": 2, "max": 5, "reasoning": "weak"}],
            "summary": "needs work",
        }
    )
    payload = _successful_chat(report)
    with patch("ai_response_grader_cli.client.urllib.request.urlopen", return_value=_FakeResponse(payload)):
        result = client.grade("text", pass_threshold=80.0)
    assert result.passed is False
    assert result.percentage == 40.0
