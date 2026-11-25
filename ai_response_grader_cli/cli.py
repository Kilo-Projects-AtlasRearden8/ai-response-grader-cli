"""Command-line interface for the AI response grader."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Iterable, Optional

from .client import ChatMessage, GradeResult, GraderClient, GraderError
from .config import Config
from .disclaimer import DISCLAIMER_BORDER, format_disclaimer
from .rubric import load_rubric
from .storage import save_grade


DEFAULT_SYSTEM_PROMPT = (
    "You are an impartial grading assistant. Grade the AI response against "
    "the rubric and reply with ONLY a JSON grade report."
)


def read_input(source: Optional[str], paths: Iterable[str]) -> str:
    """Read text from --file arguments, a positional source, or stdin."""
    chunks: list[str] = []
    for path in paths:
        with open(path, "r", encoding="utf-8") as handle:
            chunks.append(handle.read())
    if source is not None:
        chunks.append(source)
    if chunks:
        return "\n\n".join(chunks)
    return sys.stdin.read()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ai-response-grader",
        description=(
            "Grade AI responses against a rubric with a local, OpenAI-compatible "
            "LLM endpoint (default Ollama). Grades are saved locally."
        ),
    )
    parser.add_argument(
        "response",
        nargs="?",
        help="AI response text to grade (or use --file / stdin).",
    )
    parser.add_argument(
        "--file",
        action="append",
        default=[],
        metavar="PATH",
        help="Read the AI response from a file (repeatable).",
    )
    parser.add_argument(
        "--prompt",
        default=None,
        metavar="TEXT",
        help="The original prompt given to the AI (helps judge relevance).",
    )
    parser.add_argument(
        "--rubric",
        default=None,
        metavar="PATH",
        help="JSON rubric file (default: built-in rubric).",
    )
    parser.add_argument(
        "--endpoint",
        default=None,
        metavar="URL",
        help="OpenAI-compatible base URL (default: http://localhost:11434, or $AI_RESPONSE_GRADER_ENDPOINT).",
    )
    parser.add_argument(
        "--model",
        default=None,
        metavar="NAME",
        help="Model name (default: llama3, or $AI_RESPONSE_GRADER_MODEL).",
    )
    parser.add_argument(
        "--timeout",
        default=None,
        metavar="SECONDS",
        type=int,
        help="HTTP request timeout in seconds (default: 60, or $AI_RESPONSE_GRADER_TIMEOUT).",
    )
    parser.add_argument(
        "--output",
        default=None,
        metavar="PATH",
        help="Write the grade report to this file instead of printing it.",
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        metavar="DIR",
        help="Directory for saved grades (default: grades, or $AI_RESPONSE_GRADER_OUTPUT_DIR).",
    )
    parser.add_argument(
        "--format",
        default="text",
        choices=["text", "json"],
        help="Report format: text (default) or json.",
    )
    parser.add_argument(
        "--pass-threshold",
        default=80.0,
        type=float,
        metavar="PERCENT",
        help="Pass threshold in percent (default: 80).",
    )
    parser.add_argument(
        "--no-save",
        action="store_true",
        help="Do not save the grade locally.",
    )
    parser.add_argument(
        "--no-disclaimer",
        action="store_true",
        help="Suppress the education-only disclaimer banner.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version="ai-response-grader 0.1.0",
    )
    return parser


def render_text(result: GradeResult) -> str:
    status = "PASS" if result.passed else "FAIL"
    lines = [
        "# AI Response Grade Report",
        "",
        f"Overall: {result.total_score:.1f} / {result.max_total:.1f}  ({result.percentage:.1f}%)  —  {status}",
        "",
        "| Criterion | Score | Max | Reasoning |",
        "|---|---|---|---|",
    ]
    for criterion in result.criteria:
        lines.append(
            f"| {criterion['name']} | {criterion['score']} | {criterion['max']} | {criterion['reasoning']} |"
        )
    lines.append("")
    lines.append(f"Summary: {result.summary}")
    return "\n".join(lines)


def render_json(result: GradeResult) -> str:
    return json.dumps(
        {
            "criteria": result.criteria,
            "total_score": result.total_score,
            "max_total": result.max_total,
            "percentage": result.percentage,
            "passed": result.passed,
            "summary": result.summary,
        },
        indent=2,
    )


def run(args: Optional[list[str]] = None) -> int:
    parser = build_parser()
    namespace = parser.parse_args(args)

    config = Config.from_env()
    if namespace.endpoint is not None:
        config.endpoint = namespace.endpoint
    if namespace.model is not None:
        config.model = namespace.model
    if namespace.timeout is not None:
        config.timeout = namespace.timeout
    if namespace.output_dir is not None:
        config.output_dir = namespace.output_dir

    try:
        response_text = read_input(namespace.response, namespace.file)
    except OSError as exc:
        print(f"error: could not read input: {exc}", file=sys.stderr)
        return 1
    if not response_text.strip():
        print("error: no response text provided (use an argument, --file, or stdin)", file=sys.stderr)
        return 1

    rubric = load_rubric(namespace.rubric)
    client = GraderClient(
        endpoint=config.endpoint, model=config.model, timeout=config.timeout
    )

    try:
        result = client.grade(
            response_text,
            original_prompt=namespace.prompt,
            rubric=rubric,
            pass_threshold=namespace.pass_threshold,
        )
    except GraderError as exc:
        print(f"error: {exc}", file=sys.stderr)
        print(
            "tip: start a local Ollama server (ollama serve) or point --endpoint at a "
            "running OpenAI-compatible server.",
            file=sys.stderr,
        )
        return 1

    content = render_json(result) if namespace.format == "json" else render_text(result)

    saved_path = None
    if not namespace.no_save:
        source = namespace.response or (namespace.file[0] if namespace.file else "stdin")
        saved_path = save_grade(content, source=source, output_dir=config.output_dir)

    if namespace.output:
        try:
            with open(namespace.output, "w", encoding="utf-8") as handle:
                handle.write(content + "\n")
        except OSError as exc:
            print(f"error: could not write output file: {exc}", file=sys.stderr)
            return 1
    else:
        output_parts: list[str] = []
        if not namespace.no_disclaimer:
            output_parts.append(format_disclaimer())
        output_parts.append(content)
        if not namespace.no_disclaimer:
            output_parts.append(format_disclaimer())
        print("\n".join(output_parts))

    if saved_path is not None:
        print(f"\nsaved locally: {saved_path}", file=sys.stderr)
    return 0


def main() -> None:
    sys.exit(run())


if __name__ == "__main__":
    main()
