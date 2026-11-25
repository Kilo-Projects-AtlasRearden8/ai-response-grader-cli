# STATUS

## What was built

`ai-response-grader` — a local-first Python CLI that grades AI responses
against a rubric through a configurable OpenAI-compatible endpoint (default:
Ollama at `http://localhost:11434`).

Project contents:

- `pyproject.toml` — packaging, `ai-response-grader` console script, pytest config
- `ai_response_grader_cli/` — package:
  - `client.py` — `GraderClient` POSTs to `/v1/chat/completions`, asks the model
    for a JSON grade report, parses and validates it, converts transport
    failures into `GraderError`; `GradeResult` holds per-criterion scores,
    total, percentage, pass/fail
  - `config.py` — `Config` with defaults overridable via `AI_RESPONSE_GRADER_*`
    environment variables
  - `rubric.py` — `Rubric`/`Criterion` model, built-in default rubric
    (Accuracy, Relevance, Clarity, Completeness, Tone), `load_rubric` from JSON
  - `storage.py` — timestamped Markdown grade reports saved to a local directory
    (`grades/` by default), plus `list_grades`
  - `disclaimer.py` — education-only disclaimer banner printed with every run
  - `cli.py` — argparse CLI: response argument, `--file` (repeatable), stdin,
    `--prompt`, `--rubric`, `--endpoint`, `--model`, `--timeout`, `--output`,
    `--output-dir`, `--format text|json`, `--pass-threshold`, `--no-save`,
    `--no-disclaimer`, `--version`
- `tests/` — 21 tests, all mocked at `urllib.request.urlopen`; no network, no
  API keys
- `LICENSE` — MIT, `Copyright (c) 2026 Asdale Dynamics, LLC`
- `README.md` — usage, local-first disclaimers, credits Asdale Dynamics, LLC
- `.gitignore` — Python/venv/build artifacts
- `STATUS.md` — this file

## How to run

```bash
# create & activate a virtualenv (recommended)
python3 -m venv .venv
.venv/bin/pip install -e .

# grade text directly (needs a running endpoint; Ollama default)
.venv/bin/ai-response-grader --no-save "The AI response text."

# grade with the original prompt for context
.venv/bin/ai-response-grader --prompt "What is 2+2?" --no-save "The answer is 4."

# grade from a file with defaults
.venv/bin/ai-response-grader --file response.txt

# read from stdin
cat response.txt | .venv/bin/ai-response-grader

# different endpoint / model (any OpenAI-compatible server)
.venv/bin/ai-response-grader --endpoint http://localhost:1234/v1 --model qwen2.5 --file response.txt

# custom rubric, JSON output, specific pass threshold
.venv/bin/ai-response-grader --rubric my-rubric.json --format json --pass-threshold 90 --no-save --no-disclaimer --file response.txt

# write to a file, suppress disclaimer banner
.venv/bin/ai-response-grader --no-disclaimer --output grade.md --file response.txt

# configure defaults via environment
export AI_RESPONSE_GRADER_ENDPOINT=http://localhost:11434
export AI_RESPONSE_GRADER_MODEL=llama3
export AI_RESPONSE_GRADER_OUTPUT_DIR=grades

# run tests (fully mocked, offline)
.venv/bin/python -m pytest
```

Grades are saved to `grades/<utc-timestamp>-<slug>.md` unless `--no-save` is
passed. Every run prints an education-only disclaimer unless `--no-disclaimer`
is passed.

Ollama setup: `ollama pull llama3` then `ollama serve`, then run the CLI.

## Verification results

- `python3 -m venv .venv && .venv/bin/pip install -e .` — builds and installs
  the editable package successfully
- `.venv/bin/python -m pytest` — **23 passed**
  - 6 client tests (parsed grade result, payload shape, connection error, bad
    response shape, invalid JSON, below-threshold fail) — all mocked, no network
  - 6 CLI tests (print report, output file, JSON format, empty input rejection,
    endpoint error nonzero, local save) — client faked, no network
  - 5 rubric tests (default rubric, max score, load default, load from JSON file)
  - 6 storage tests (slugify, save, default filename, custom filename, listing)
- `.venv/bin/ai-response-grader --version` — prints `ai-response-grader 0.1.0`
- `.venv/bin/ai-response-grader --help` — prints usage
- `.venv/bin/ai-response-grader --no-disclaimer --no-save "..."` — runs and
  reports a clear, actionable error with exit code 1 when no endpoint is reachable
- No `.github/workflows` added; no secrets, API keys, or personal data in any
  file; nothing pushed or published

## Known gaps

- Requires a running OpenAI-compatible endpoint (Ollama by default); the CLI
  itself has no offline/mock mode (mocking exists only in tests).
- No streaming responses; waits for the full completion.
- Relies on the model returning valid JSON; malformed JSON is reported as an
  error rather than repaired.
- Single-shot grading only; no conversation history or multi-turn feedback.
- Saved grades are plain Markdown files with no index, search, or pruning.
- Assumes the target endpoint exposes OpenAI-compatible
  `/v1/chat/completions` (Ollama does in current releases).
