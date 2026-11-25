import io
import sys

from ai_response_grader_cli.cli import run
from ai_response_grader_cli.client import GradeResult, GraderError
from ai_response_grader_cli.config import Config


FIXED_RESULT = GradeResult(
    criteria=[{"name": "Accuracy", "score": 4.0, "max": 5.0, "reasoning": "facts check out"}],
    total_score=4.0,
    max_total=5.0,
    percentage=80.0,
    passed=True,
    summary="Good work.",
)


def _install_fake_client(monkeypatch, result=FIXED_RESULT):
    import ai_response_grader_cli.cli as cli_mod

    class FakeClient:
        def __init__(self, **kwargs):
            pass

        def grade(self, response_text, original_prompt=None, rubric=None, pass_threshold=80.0):
            return result

    monkeypatch.setattr(cli_mod, "GraderClient", FakeClient)


def _env_config(tmp_path, monkeypatch):
    monkeypatch.setattr(
        Config,
        "from_env",
        classmethod(
            lambda cls: Config(
                endpoint="http://localhost:11434",
                model="llama3",
                output_dir=str(tmp_path / "grades"),
                timeout=60,
            )
        ),
    )


def test_run_prints_report(tmp_path, monkeypatch, capsys):
    _install_fake_client(monkeypatch)
    _env_config(tmp_path, monkeypatch)
    code = run(["--no-disclaimer", "--no-save", "the AI response"])
    assert code == 0
    captured = capsys.readouterr()
    assert "AI Response Grade Report" in captured.out
    assert "80.0%" in captured.out
    assert "PASS" in captured.out


def test_run_writes_output_file(tmp_path, monkeypatch):
    _install_fake_client(monkeypatch)
    _env_config(tmp_path, monkeypatch)
    out_file = tmp_path / "out.txt"
    code = run(["--no-disclaimer", "--no-save", "--output", str(out_file), "some text"])
    assert code == 0
    assert out_file.read_text(encoding="utf-8").strip().endswith("Good work.")


def test_run_json_format(tmp_path, monkeypatch, capsys):
    _install_fake_client(monkeypatch)
    _env_config(tmp_path, monkeypatch)
    code = run(["--no-disclaimer", "--no-save", "--format", "json", "text"])
    assert code == 0
    captured = capsys.readouterr()
    data = __import__("json").loads(captured.out)
    assert data["passed"] is True


def test_run_rejects_empty_input(monkeypatch, capsys):
    _install_fake_client(monkeypatch)
    monkeypatch.setattr(sys, "stdin", io.StringIO(""))
    code = run(["--no-disclaimer", "--no-save"])
    assert code != 0
    captured = capsys.readouterr()
    assert "no response text provided" in captured.err


def test_run_endpoint_error_returns_nonzero(tmp_path, monkeypatch, capsys):
    import ai_response_grader_cli.cli as cli_mod

    class FakeClient:
        def __init__(self, **kwargs):
            pass

        def grade(self, response_text, original_prompt=None, rubric=None, pass_threshold=80.0):
            raise GraderError("connection refused")

    monkeypatch.setattr(cli_mod, "GraderClient", FakeClient)
    _env_config(tmp_path, monkeypatch)
    code = run(["--no-disclaimer", "--no-save", "text"])
    assert code == 1
    captured = capsys.readouterr()
    assert "connection refused" in captured.err


def test_run_saves_locally(tmp_path, monkeypatch, capsys):
    _install_fake_client(monkeypatch)
    _env_config(tmp_path, monkeypatch)
    code = run(["--no-disclaimer", "saved response text"])
    assert code == 0
    saved = list((tmp_path / "grades").glob("*.md"))
    assert len(saved) == 1
    content = saved[0].read_text(encoding="utf-8")
    assert "AI Response Grade Report" in content
    captured = capsys.readouterr()
    assert f"saved locally: {saved[0]}" in captured.err
