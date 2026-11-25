"""Rubric definition and scoring for AI response grading."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass
class Criterion:
    name: str
    description: str
    weight: float = 1.0


@dataclass
class Rubric:
    name: str
    criteria: list[Criterion] = field(default_factory=list)

    @property
    def max_score(self) -> float:
        return sum(c.weight * 5 for c in self.criteria)

    def add(self, criterion: Criterion) -> None:
        self.criteria.append(criterion)


DEFAULT_RUBRIC = Rubric(
    name="Default AI Response Rubric",
    criteria=[
        Criterion("Accuracy", "Facts are correct; no made-up information or hallucinations.", weight=1.5),
        Criterion("Relevance", "Directly answers the original prompt or question.", weight=1.5),
        Criterion("Clarity", "Easy to read and well organized.", weight=1.0),
        Criterion("Completeness", "Covers every part of the request.", weight=1.0),
        Criterion("Tone", "Respectful and appropriate for the intended audience.", weight=1.0),
    ],
)


def load_rubric(path: Optional[str]) -> Rubric:
    if path is None:
        return DEFAULT_RUBRIC
    text = Path(path).read_text(encoding="utf-8")
    data = json.loads(text)
    criteria = [
        Criterion(
            name=item["name"],
            description=item.get("description", ""),
            weight=float(item.get("weight", 1.0)),
        )
        for item in data.get("criteria", [])
    ]
    return Rubric(name=data.get("name", Path(path).stem), criteria=criteria)
