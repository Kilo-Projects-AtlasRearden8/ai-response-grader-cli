"""HTTP client for OpenAI-compatible chat/completions endpoints."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Iterable, Optional

from .rubric import DEFAULT_RUBRIC, Rubric


@dataclass
class ChatMessage:
    role: str
    content: str


class GraderError(Exception):
    """Raised when the grading endpoint cannot be reached or fails."""


@dataclass
class GradeResult:
    criteria: list[dict]
    total_score: float
    max_total: float
    percentage: float
    passed: bool
    summary: str


DEFAULT_SYSTEM_PROMPT = (
    "You are an impartial grading assistant. You will be given a rubric, the "
    "original prompt given to an AI, and the AI's response. Grade the "
    "response against each criterion, scoring each from 1 to 5. Reply with "
    "ONLY a JSON object: {\"criteria\": [{\"name\": \"Accuracy\", \"score\": 4, "
    "\"max\": 5, \"reasoning\": \"...\"}], \"summary\": \"brief overall note\"}. "
    "Do not include any text outside the JSON."
)


class GraderClient:
    """Thin client over an OpenAI-compatible /v1/chat/completions endpoint.

    Default target is a local Ollama instance (http://localhost:11434), which
    exposes an OpenAI-compatible chat API. No API keys are ever required or
    sent.
    """

    def __init__(
        self,
        endpoint: str = "http://localhost:11434",
        model: str = "llama3",
        timeout: int = 60,
    ) -> None:
        self.endpoint = endpoint.rstrip("/")
        self.model = model
        self.timeout = timeout

    def _chat_url(self) -> str:
        return f"{self.endpoint}/v1/chat/completions"

    def _build_user_message(
        self,
        response_text: str,
        original_prompt: Optional[str],
        rubric: Rubric,
    ) -> str:
        lines = [
            f"Rubric: {rubric.name}",
            "",
            "Criteria (score each 1-5):",
        ]
        for criterion in rubric.criteria:
            lines.append(f"- {criterion.name} (weight {criterion.weight}): {criterion.description}")
        lines.append("")
        if original_prompt:
            lines.append("Original prompt given to the AI:")
            lines.append(original_prompt)
            lines.append("")
        lines.append("AI response to grade:")
        lines.append(response_text)
        lines.append("")
        lines.append("Reply with ONLY the JSON grade report described in the system prompt.")
        return "\n".join(lines)

    def grade(
        self,
        response_text: str,
        original_prompt: Optional[str] = None,
        rubric: Optional[Rubric] = None,
        system_prompt: Optional[str] = None,
        pass_threshold: float = 80.0,
    ) -> GradeResult:
        """Send the response and rubric to the endpoint and return a parsed grade."""
        if rubric is None:
            rubric = DEFAULT_RUBRIC
        if system_prompt is None:
            system_prompt = DEFAULT_SYSTEM_PROMPT

        messages: list[ChatMessage] = []
        if system_prompt:
            messages.append(ChatMessage("system", system_prompt))
        messages.append(ChatMessage("user", self._build_user_message(response_text, original_prompt, rubric)))

        payload = {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "stream": False,
        }
        data = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            self._chat_url(),
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = response.read()
        except urllib.error.URLError as exc:
            raise GraderError(f"Could not reach grading endpoint {self.endpoint}: {exc}") from exc

        try:
            parsed = json.loads(body)
            content = parsed["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise GraderError(f"Unexpected response shape from endpoint: {exc}") from exc

        try:
            report = json.loads(content)
        except json.JSONDecodeError as exc:
            raise GraderError(f"Endpoint did not return valid JSON: {exc}") from exc

        criteria_in = report.get("criteria", [])
        criteria_out: list[dict] = []
        for item in criteria_in:
            try:
                score = float(item.get("score", 0))
                max_score = float(item.get("max", 5))
            except (TypeError, ValueError) as exc:
                raise GraderError(f"Invalid criterion score in endpoint response: {exc}") from exc
            criteria_out.append(
                {
                    "name": str(item.get("name", "")),
                    "score": score,
                    "max": max_score,
                    "reasoning": str(item.get("reasoning", "")),
                }
            )

        total_score = sum(c["score"] for c in criteria_out)
        max_total = sum(c["max"] for c in criteria_out)
        percentage = (total_score / max_total * 100.0) if max_total else 0.0
        passed = percentage >= pass_threshold

        return GradeResult(
            criteria=criteria_out,
            total_score=total_score,
            max_total=max_total,
            percentage=percentage,
            passed=passed,
            summary=str(report.get("summary", "")),
        )
