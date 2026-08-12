from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass

from portfolio_project_rag.config import Settings
from portfolio_project_rag.prompting import SYSTEM_PROMPT, build_user_prompt


@dataclass(frozen=True)
class LLMResult:
    answer: str
    used_llm: bool


class LLMError(RuntimeError):
    pass


def mock_answer(question: str, context: str) -> LLMResult:
    intro = "I found relevant project context for your question."
    first_project = ""
    for line in context.splitlines():
        if line.startswith("Project: "):
            first_project = line.removeprefix("Project: ").strip()
            break
    if first_project:
        intro = f"The strongest match is {first_project}."
    summary_lines = [
        line
        for line in context.splitlines()
        if line.startswith("Summary: ") or line.startswith("- ")
    ][:5]
    details = " ".join(line.removeprefix("Summary: ").removeprefix("- ") for line in summary_lines)
    answer = f"{intro} {details}".strip()
    return LLMResult(answer=answer, used_llm=False)


def generate_answer(question: str, context: str, settings: Settings) -> LLMResult:
    if not settings.llm_enabled or settings.llm_provider == "mock":
        return mock_answer(question, context)
    if settings.llm_provider != "openai":
        raise LLMError(f"Unsupported LLM provider: {settings.llm_provider}")
    if not settings.openai_api_key:
        raise LLMError("OPENAI_API_KEY is required when LLM_PROVIDER=openai")
    return openai_answer(question, context, settings)


def openai_answer(question: str, context: str, settings: Settings) -> LLMResult:
    payload = {
        "model": settings.openai_model,
        "input": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_user_prompt(question, context)},
        ],
        "max_output_tokens": settings.max_output_tokens,
    }
    request = urllib.request.Request(
        f"{settings.openai_base_url.rstrip('/')}/responses",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "authorization": f"Bearer {settings.openai_api_key}",
            "content-type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise LLMError(f"LLM provider error: HTTP {exc.code}: {body[:300]}") from exc
    except urllib.error.URLError as exc:
        raise LLMError(f"LLM provider connection error: {exc.reason}") from exc

    text = data.get("output_text")
    if isinstance(text, str) and text.strip():
        return LLMResult(answer=text.strip(), used_llm=True)

    output = data.get("output", [])
    fragments: list[str] = []
    for item in output:
        for content in item.get("content", []):
            if content.get("type") in {"output_text", "text"}:
                fragments.append(str(content.get("text", "")))
    answer = "\n".join(fragment for fragment in fragments if fragment).strip()
    if not answer:
        raise LLMError("LLM response did not contain text")
    return LLMResult(answer=answer, used_llm=True)
