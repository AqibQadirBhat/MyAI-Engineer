from app.rag.pipeline import RAGPipeline
from app.rag.answerer import GroundedAnswerer


class RecordingProvider:
    def __init__(self):
        self.prompt = None

    def generate(self, prompt):
        self.prompt = prompt
        return "MyAIEngineer is an AI software engineering platform."


def test_complete_document_to_answer_pipeline(tmp_path):
    document = tmp_path / "myai_engineer_intro.txt"
    document.write_text(
        "MyAIEngineer is a personal AI software engineering platform. "
        "It helps plan, build, test, debug and improve software projects.",
        encoding="utf-8",
    )

    pipeline = RAGPipeline(tmp_path / "knowledge.db")
    pipeline.add_document(document)

    provider = RecordingProvider()
    answerer = GroundedAnswerer(
        retriever=pipeline.retriever,
        provider=provider,
    )

    result = answerer.answer(
        "What is MyAIEngineer and what does it do?"
    )

    assert result.used_knowledge is True
    assert "myai_engineer_intro.txt" in result.sources
    assert provider.prompt is not None
    assert "software engineering platform" in provider.prompt
    assert result.answer.startswith("MyAIEngineer")


def test_complete_pipeline_rejects_unrelated_question(tmp_path):
    document = tmp_path / "project.txt"
    document.write_text(
        "MyAIEngineer builds and tests software projects.",
        encoding="utf-8",
    )

    pipeline = RAGPipeline(tmp_path / "knowledge.db")
    pipeline.add_document(document)

    provider = RecordingProvider()
    answerer = GroundedAnswerer(pipeline.retriever, provider)

    result = answerer.answer("Explain quantum entanglement")

    assert result.used_knowledge is False
    assert result.sources == []
    assert provider.prompt is None
