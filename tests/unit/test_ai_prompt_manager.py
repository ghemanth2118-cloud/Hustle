"""Unit tests for backend.ai.prompt_manager."""

from __future__ import annotations

from backend.ai.prompt_manager import PromptManager


def test_prompt_manager_loads_versioned_grounded_answer_prompt() -> None:
    """Loads grounded_answer_v1.txt with version, untrusted-data rule, and renders variables."""
    pm = PromptManager()
    tpl = pm.load("grounded_answer_v1.txt")

    assert tpl.version == "grounded_answer_v1"
    assert "UNTRUSTED DATA" in tpl.system_prompt
    assert "NEVER write page numbers" in tpl.system_prompt

    rendered = tpl.render_user(
        context='<untrusted_document_context>\n<chunk id="c1">Text</chunk>\n</untrusted_document_context>',
        question="What is velocity?",
    )
    assert '<chunk id="c1">Text</chunk>' in rendered
    assert "What is velocity?" in rendered
