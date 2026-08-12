from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel

from portfolio_project_rag.config import load_settings
from portfolio_project_rag.llm import LLMError, generate_answer
from portfolio_project_rag.projects import load_project_cards
from portfolio_project_rag.rate_limit import InMemoryRateLimiter
from portfolio_project_rag.retrieval import ProjectRetriever, build_context

settings = load_settings()
cards = load_project_cards(settings.project_data_dir)
retriever = ProjectRetriever(cards)
limiter = InMemoryRateLimiter(settings.rate_limit_per_minute, settings.rate_limit_burst)
app = FastAPI(title="Portfolio Project RAG", version="0.1.0")


class AskRequest(BaseModel):
    question: str


class AskResponse(BaseModel):
    answer: str
    citations: list[dict[str, str]]
    used_llm: bool


@app.get("/health")
def health() -> dict[str, Any]:
    return {
        "ok": True,
        "project_count": len(cards),
        "llm_enabled": settings.llm_enabled,
        "provider": settings.llm_provider,
    }


@app.post("/ask", response_model=AskResponse)
def ask(payload: AskRequest, request: Request) -> AskResponse:
    client = request.client.host if request.client else "unknown"
    if not limiter.allow(client):
        raise HTTPException(status_code=429, detail="Rate limit exceeded")

    question = payload.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question is required")
    if len(question) > settings.max_question_chars:
        raise HTTPException(status_code=400, detail="Question is too long")

    results = retriever.search(question)
    if not results:
        return AskResponse(
            answer="I do not know from the project context I have.",
            citations=[],
            used_llm=False,
        )

    context, citations = build_context(results, settings.max_context_chars)
    try:
        llm_result = generate_answer(question, context, settings)
    except LLMError:
        llm_result = generate_answer(question, context, settings.__class__(llm_enabled=False))

    return AskResponse(
        answer=llm_result.answer,
        citations=citations,
        used_llm=llm_result.used_llm,
    )
