from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass

from portfolio_project_rag.projects import ProjectCard

TOKEN_RE = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_\-]+")


def tokenize(text: str) -> list[str]:
    return [match.group(0).lower() for match in TOKEN_RE.finditer(text)]


@dataclass(frozen=True)
class SearchResult:
    card: ProjectCard
    score: float


class ProjectRetriever:
    def __init__(self, cards: list[ProjectCard]):
        self.cards = cards
        self.documents = [tokenize(card.searchable_text()) for card in cards]
        self.doc_freq = self._document_frequencies()
        total_length = sum(len(doc) for doc in self.documents)
        self.avg_doc_length = total_length / max(len(self.documents), 1)

    def _document_frequencies(self) -> Counter[str]:
        counts: Counter[str] = Counter()
        for doc in self.documents:
            counts.update(set(doc))
        return counts

    def search(self, query: str, top_k: int = 4) -> list[SearchResult]:
        query_terms = tokenize(query)
        if not query_terms:
            return []

        scored: list[SearchResult] = []
        for card, doc in zip(self.cards, self.documents, strict=True):
            score = self._score_doc(query_terms, doc)
            if score > 0:
                scored.append(SearchResult(card=card, score=score))
        return sorted(scored, key=lambda result: result.score, reverse=True)[:top_k]

    def _score_doc(self, query_terms: list[str], doc: list[str]) -> float:
        if not doc:
            return 0.0
        term_counts = Counter(doc)
        doc_length = len(doc)
        total_docs = max(len(self.documents), 1)
        k1 = 1.5
        b = 0.75
        score = 0.0
        for term in query_terms:
            term_freq = term_counts.get(term, 0)
            if term_freq == 0:
                continue
            docs_with_term = self.doc_freq.get(term, 0)
            idf = math.log(1 + (total_docs - docs_with_term + 0.5) / (docs_with_term + 0.5))
            denom = term_freq + k1 * (1 - b + b * doc_length / max(self.avg_doc_length, 1))
            score += idf * (term_freq * (k1 + 1)) / denom
        return score


def build_context(results: list[SearchResult], max_chars: int) -> tuple[str, list[dict[str, str]]]:
    chunks: list[str] = []
    citations: list[dict[str, str]] = []
    remaining = max_chars
    for result in results:
        context = result.card.to_context()
        if len(context) > remaining:
            context = context[: max(remaining, 0)].rstrip()
        if context:
            chunks.append(context)
            citations.append(result.card.citation())
            remaining -= len(context)
        if remaining <= 0:
            break
    return "\n\n---\n\n".join(chunks), citations
