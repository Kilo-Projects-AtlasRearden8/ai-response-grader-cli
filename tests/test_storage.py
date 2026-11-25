from pathlib import Path

from ai_response_grader_cli.storage import save_grade, list_grades, slugify


def test_slugify():
    assert slugify("Hello, World!") == "hello-world"
    assert slugify("---") == "grade"
    assert slugify("AI & Grading: a rubric") == "ai-grading-a-rubric"


def test_save_grade_creates_file(tmp_path):
    out_dir = tmp_path / "grades"
    path = save_grade("grade report content", source="my response", output_dir=str(out_dir))
    assert path.exists()
    content = path.read_text(encoding="utf-8")
    assert "grade report content" in content
    assert "my response" in content
    assert "created-at" in content


def test_save_grade_default_filename(tmp_path):
    out_dir = tmp_path / "grades"
    path = save_grade("grade report content", source="my response", output_dir=str(out_dir))
    assert path.name.startswith("20")
    assert path.name.endswith("-my-response.md")


def test_save_grade_custom_filename(tmp_path):
    out_dir = tmp_path / "grades"
    path = save_grade("grade report content", source="anything", output_dir=str(out_dir), filename="custom.md")
    assert path.name == "custom.md"


def test_list_grades_empty(tmp_path):
    assert list_grades(output_dir=str(tmp_path / "nope")) == []


def test_list_grades_returns_md_sorted(tmp_path):
    out_dir = tmp_path / "grades"
    out_dir.mkdir()
    (out_dir / "a.md").write_text("a", encoding="utf-8")
    (out_dir / "b.md").write_text("b", encoding="utf-8")
    (out_dir / "notes.txt").write_text("ignore", encoding="utf-8")
    listed = list_grades(output_dir=str(out_dir))
    names = [p.name for p in listed]
    assert set(names) == {"a.md", "b.md"}
    assert "notes.txt" not in names
