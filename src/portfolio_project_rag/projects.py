from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class ProjectCard:
    id: str
    name: str
    status: str
    summary: str
    tech: list[str] = field(default_factory=list)
    highlights: list[str] = field(default_factory=list)
    links: dict[str, str] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ProjectCard:
        required = ["id", "name", "status", "summary"]
        missing = [key for key in required if not str(data.get(key, "")).strip()]
        if missing:
            raise ValueError(f"Project card is missing required fields: {', '.join(missing)}")
        return cls(
            id=str(data["id"]),
            name=str(data["name"]),
            status=str(data["status"]),
            summary=str(data["summary"]),
            tech=[str(item) for item in data.get("tech", [])],
            highlights=[str(item) for item in data.get("highlights", [])],
            links={str(key): str(value) for key, value in data.get("links", {}).items()},
        )

    def searchable_text(self) -> str:
        parts = [self.name, self.status, self.summary, *self.tech, *self.highlights]
        return "\n".join(part for part in parts if part)

    def citation(self) -> dict[str, str]:
        return {"id": self.id, "name": self.name}

    def to_context(self) -> str:
        highlights = "\n".join(f"- {item}" for item in self.highlights)
        tech = ", ".join(self.tech)
        links = "\n".join(f"- {key}: {value}" for key, value in self.links.items())
        return (
            f"Project: {self.name}\n"
            f"ID: {self.id}\n"
            f"Status: {self.status}\n"
            f"Summary: {self.summary}\n"
            f"Tech: {tech}\n"
            f"Highlights:\n{highlights}\n"
            f"Links:\n{links}"
        )


def load_project_cards(data_dir: str | Path) -> list[ProjectCard]:
    root = Path(data_dir)
    if not root.exists():
        return []
    cards: list[ProjectCard] = []
    for path in sorted(root.glob("*.json")):
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        cards.append(ProjectCard.from_dict(data))
    return cards
