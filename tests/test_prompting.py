from portfolio_project_rag.prompting import SYSTEM_PROMPT


def test_system_prompt_limits_scope_and_tools():
    assert "Answer only using the provided project context" in SYSTEM_PROMPT
    assert "Do not claim to have tools" in SYSTEM_PROMPT
    assert "secrets" in SYSTEM_PROMPT
