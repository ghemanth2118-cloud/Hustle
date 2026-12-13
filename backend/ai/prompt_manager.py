"""Versioned prompt loader and renderer for backend/ai/prompts/*.txt."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

_DEFAULT_PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"


@dataclass(frozen=True)
class PromptTemplate:
    """Loaded versioned prompt with system and user sections."""

    name: str
    version: str
    system_prompt: str
    user_template: str

    def render_user(self, *, context: str, question: str) -> str:
        """Render the user prompt with context and question."""
        return self.user_template.format(context=context, question=question)


class PromptManager:
    """Loads versioned prompt templates from disk."""

    def __init__(self, prompts_dir: str | Path | None = None) -> None:
        self.prompts_dir = Path(prompts_dir) if prompts_dir is not None else _DEFAULT_PROMPTS_DIR
        self._cache: dict[str, PromptTemplate] = {}

    def load(self, filename: str = "grounded_answer_v1.txt") -> PromptTemplate:
        """Load and parse a versioned prompt file."""
        if filename in self._cache:
            return self._cache[filename]

        path = self.prompts_dir / filename
        if not path.is_file():
            raise FileNotFoundError(f"Prompt file not found: {path}")

        raw = path.read_text(encoding="utf-8")
        version = path.stem
        lines = raw.splitlines()
        if lines and lines[0].startswith("# version:"):
            version = lines[0].split(":", 1)[1].strip()
            body = "\n".join(lines[1:])
        else:
            body = raw

        if "[SYSTEM]" not in body or "[USER]" not in body:
            raise ValueError(f"Prompt file {filename!r} must contain [SYSTEM] and [USER] sections.")

        _, rest = body.split("[SYSTEM]", 1)
        system_part, user_part = rest.split("[USER]", 1)

        template = PromptTemplate(
            name=path.stem,
            version=version,
            system_prompt=system_part.strip(),
            user_template=user_part.strip(),
        )
        self._cache[filename] = template
        return template
