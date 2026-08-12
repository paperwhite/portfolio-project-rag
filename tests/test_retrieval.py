from portfolio_project_rag.projects import ProjectCard
from portfolio_project_rag.retrieval import ProjectRetriever, build_context


def test_retriever_finds_project_by_technical_terms():
    card = ProjectCard(
        id="forensic-energy-map",
        name="Forensic Energy Map",
        status="research baseline",
        summary="Learns spatial forensic energy maps for AI image detection.",
        tech=["Python", "PyTorch", "computer vision"],
        highlights=["Patchwise spectral-energy teacher"],
    )
    retriever = ProjectRetriever([card])

    results = retriever.search("Which project uses PyTorch vision maps?")

    assert results
    assert results[0].card.id == "forensic-energy-map"


def test_build_context_respects_character_cap():
    card = ProjectCard(
        id="long",
        name="Long Project",
        status="draft",
        summary="x" * 1000,
    )
    retriever = ProjectRetriever([card])
    results = retriever.search("long project")

    context, citations = build_context(results, max_chars=80)

    assert len(context) <= 80
    assert citations == [{"id": "long", "name": "Long Project"}]
