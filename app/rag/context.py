from __future__ import annotations


def build_rag_prompt(
    question: str,
    chunks: list[dict],
    max_context_chars: int = 6000,
) -> str:
    """Build a grounded question-answering prompt from retrieved documents."""

    if not question.strip():
        raise ValueError("Question cannot be empty")

    if max_context_chars <= 0:
        raise ValueError("Context limit must be positive")

    passages = []
    remaining = max_context_chars

    for index, chunk in enumerate(chunks, start=1):
        content = str(chunk.get("content", "")).strip()
        source = str(
            chunk.get("source")
            or chunk.get("filename")
            or "Unknown source"
        )

        if not content or remaining <= 0:
            continue

        content = content[:remaining]
        passages.append(
            f"[{index}] Source: {source}\n{content}"
        )
        remaining -= len(content)

    if passages:
        context = "\n\n".join(passages)
    else:
        context = "NO RELEVANT DOCUMENT PASSAGES WERE FOUND."

    return f"""You are MyAIEngineer, an AI assistant with access to a
stored document knowledge base.

ANSWERING RULES:
- Answer the user's question using the supplied document passages.
- Do not invent facts or pretend that unsupported information is present.
- If the passages do not contain the answer, clearly say so.
- If information is incomplete, explain what is missing.
- Cite supporting sources using their passage numbers, such as [1].
- Keep answers clear and relevant.

STORED DOCUMENT PASSAGES:
{context}

USER QUESTION:
{question}

ANSWER:
"""
