"""Configuration for the AI response grader CLI.

All settings can be overridden with environment variables:
    AI_RESPONSE_GRADER_ENDPOINT   OpenAI-compatible base URL (default Ollama)
    AI_RESPONSE_GRADER_MODEL      Model name to request
    AI_RESPONSE_GRADER_OUTPUT_DIR Directory for saved grades
    AI_RESPONSE_GRADER_TIMEOUT    HTTP request timeout in seconds
"""

from __future__ import annotations

import os
from dataclasses import dataclass


DEFAULT_ENDPOINT = "http://localhost:11434"
DEFAULT_MODEL = "llama3"
DEFAULT_OUTPUT_DIR = "grades"
DEFAULT_TIMEOUT = 60


@dataclass
class Config:
    endpoint: str
    model: str
    output_dir: str
    timeout: int

    @classmethod
    def from_env(cls) -> "Config":
        return cls(
            endpoint=os.environ.get("AI_RESPONSE_GRADER_ENDPOINT", DEFAULT_ENDPOINT),
            model=os.environ.get("AI_RESPONSE_GRADER_MODEL", DEFAULT_MODEL),
            output_dir=os.environ.get("AI_RESPONSE_GRADER_OUTPUT_DIR", DEFAULT_OUTPUT_DIR),
            timeout=int(os.environ.get("AI_RESPONSE_GRADER_TIMEOUT", str(DEFAULT_TIMEOUT))),
        )
