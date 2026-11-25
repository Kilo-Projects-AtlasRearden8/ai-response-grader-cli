# AI Response Grader CLI

A local-first Python CLI that grades AI responses against a rubric using a
configurable OpenAI-compatible endpoint (default **[Ollama]** running on
`localhost:11434`). Grading results are saved locally as Markdown reports.
No API keys, no accounts, no cloud required.

Built and maintained by **Asdale Dynamics, LLC** — beginner-friendly AI
education, open-source tools, and practical apps for small businesses,
authors, and healthcare workers (education only, never medical advice).

## Features

- Grade an AI response from an argument, one or more `--file`s, or stdin
- Provide the original prompt with `--prompt` so relevance is judged fairly
- Grade against a built-in rubric or a custom `--rubric` JSON file
- Configurable OpenAI-compatible endpoint (`--endpoint`) and model (`--model`)
- Defaults to a local Ollama instance (`http://localhost:11434`)
- Saves every grade locally to a `grades/` directory (timestamped Markdown)
- Optional `--output` file, `--format json`, and `--no-save` mode
- Adjustable pass threshold (`--pass-threshold`, default 80%)
- Education-only disclaimer printed with every run
- Zero secrets, zero API keys, works fully offline once a local model is running

## Install

```bash
cd ai-response-grader-cli  # or unzip/copy this folder
python3 -m pip install -e .
```

This installs the `ai-response-grader` command on your PATH.

## Usage

Grade a response directly:

```bash
ai-response-grader "The AI's response text goes here."
```

Grade with the original prompt for context:

```bash
ai-response-grader --prompt "What is the capital of France?" "Paris is the capital of France."
```

Grade from a file:

```bash
ai-response-grader --file response.txt
```

Multiple files or stdin:

```bash
cat response.txt | ai-response-grader
ai-response-grader --file a.txt --file b.txt
```

Use a different endpoint or model (useful for any OpenAI-compatible server):

```bash
ai-response-grader --endpoint http://localhost:1234/v1 --model qwen2.5 --file response.txt
```

Use a custom rubric:

```bash
ai-response-grader --rubric my-rubric.json --file response.txt
```

Save to a specific file:

```bash
ai-response-grader --file response.txt --output grade.md
```

Emit machine-readable JSON:

```bash
ai-response-grader --format json --no-save "response text"
```

Suppress saving or the disclaimer banner:

```bash
ai-response-grader --no-save "text"
ai-response-grader --no-disclaimer "text"
```

Configure defaults with environment variables:

```bash
export AI_RESPONSE_GRADER_ENDPOINT=http://localhost:11434
export AI_RESPONSE_GRADER_MODEL=llama3
export AI_RESPONSE_GRADER_OUTPUT_DIR=grades
export AI_RESPONSE_GRADER_TIMEOUT=60
```

## Local-first by design

This tool talks only to the endpoint you configure (Ollama by default). Nothing
is uploaded, no API key is ever stored or transmitted, and grades live on your
machine under `grades/`.

## Education-only disclaimer

Every grade is printed between this banner:

```
EDUCATION ONLY -- This grade was produced by an AI model and is for
general educational purposes. It is not an evaluation of a person, and it is
not medical, legal, financial, or professional advice. Use human judgment for
decisions that affect health, finances, or legal matters.
```

AI grading can be inaccurate or inconsistent. Always review important
decisions with a human.

## Running with Ollama

1. Install Ollama from https://ollama.com and pull a model:

   ```bash
   ollama pull llama3
   ```

2. Start the server (usually automatic after install):

   ```bash
   ollama serve
   ```

3. Run the grader:

   ```bash
   ai-response-grader --file response.txt
   ```

## Tests

```bash
python3 -m pytest
```

Tests mock the HTTP endpoint, so no network, model, or API key is required.

## License

MIT License. Copyright (c) 2026 Asdale Dynamics, LLC. See `LICENSE`.

## About

**Asdale Dynamics, LLC** (Indiana, formed October 2026) is founded by Dylan
Asdale, a registered nurse turned AI author. His book *The Massive AI Manual*
and hub site dylanasdale.github.io explain AI "like a friend would": plain
English, step by step, never condescending. This CLI is part of the LLC's
open-source local-AI tooling for beginners, small businesses, authors, and
healthcare workers.
