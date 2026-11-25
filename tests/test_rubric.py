from ai_response_grader_cli.rubric import Criterion, DEFAULT_RUBRIC, Rubric, load_rubric


def test_default_rubric_has_criteria():
    assert DEFAULT_RUBRIC.name == "Default AI Response Rubric"
    assert len(DEFAULT_RUBRIC.criteria) == 5
    names = [c.name for c in DEFAULT_RUBRIC.criteria]
    assert names == ["Accuracy", "Relevance", "Clarity", "Completeness", "Tone"]


def test_rubric_max_score():
    rubric = Rubric(name="test", criteria=[
        Criterion("Accuracy", "d", weight=1.5),
        Criterion("Clarity", "d", weight=1.0),
    ])
    assert rubric.max_score == 12.5


def test_load_rubric_none_returns_default():
    assert load_rubric(None) is DEFAULT_RUBRIC


def test_load_rubric_from_file(tmp_path):
    rubric_file = tmp_path / "rubric.json"
    rubric_file.write_text(
        '{"name": "Custom", "criteria": [{"name": "Brevity", "description": "Short", "weight": 2.0}]}',
        encoding="utf-8",
    )
    rubric = load_rubric(str(rubric_file))
    assert rubric.name == "Custom"
    assert len(rubric.criteria) == 1
    assert rubric.criteria[0].name == "Brevity"
    assert rubric.criteria[0].weight == 2.0
    assert rubric.max_score == 10.0


def test_criterion_default_weight():
    assert Criterion("X", "d").weight == 1.0
