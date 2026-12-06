from __future__ import annotations

from pathlib import Path

from uuid import uuid4

from fastapi import APIRouter, HTTPException, UploadFile, File

from app.ai.mock import MockProvider
from app.api.schemas import CalculatorRequest, ChatRequest, ChatResponse
from app.memory.store import MemoryStore
from app.tools.calculator import CalculatorTool
from app.tools.registry import ToolRegistry
from app.rag.pipeline import RAGPipeline
from app.rag.store import DEFAULT_DB_PATH
from app.rag.context import build_rag_prompt


router = APIRouter()

registry = ToolRegistry()
registry.register(CalculatorTool())

chat_provider = MockProvider()
memory_store = MemoryStore()
rag_pipeline = RAGPipeline(DEFAULT_DB_PATH)


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/tools")
def list_tools() -> dict[str, object]:
    return {"tools": registry.schemas()}


@router.post("/tools/calculator")
def calculator(request: CalculatorRequest) -> dict[str, object]:
    try:
        result = registry.execute(
            "calculator",
            expression=request.expression,
        )
    except (SyntaxError, ValueError, ZeroDivisionError, OverflowError):
        raise HTTPException(
            status_code=400,
            detail="Invalid arithmetic expression.",
        )

    return {
        "tool": "calculator",
        "expression": request.expression,
        "result": result,
    }


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    conversation_id = request.conversation_id or str(uuid4())

    memory_store.save_message(
        conversation_id,
        "user",
        request.message,
    )

    retrieved_chunks = rag_pipeline.search(request.message, limit=5)

    if retrieved_chunks:
        rag_prompt = build_rag_prompt(
            request.message,
            retrieved_chunks,
        )
        response = chat_provider.generate(rag_prompt)
    else:
        response = chat_provider.generate(request.message)

    memory_store.save_message(
        conversation_id,
        "assistant",
        response,
    )

    return ChatResponse(
        conversation_id=conversation_id,
        response=response,
    )


@router.get("/chat/{conversation_id}")
def get_conversation(conversation_id: str) -> dict[str, object]:
    messages = memory_store.get_messages(conversation_id)

    return {
        "conversation_id": conversation_id,
        "messages": messages,
    }


# Document upload API
UPLOAD_DIR = Path(__file__).resolve().parents[2] / "data" / "uploads"
MAX_UPLOAD_BYTES = 5 * 1024 * 1024


@router.post("/documents/upload")
async def upload_document(file: UploadFile = File(...)):
    filename = (file.filename or "").replace("\\", "/").split("/")[-1]

    if not filename:
        raise HTTPException(status_code=400, detail="Filename is required")

    if Path(filename).suffix.lower() not in {".txt", ".md"}:
        raise HTTPException(
            status_code=400,
            detail="Only .txt and .md documents are supported",
        )

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    destination = UPLOAD_DIR / filename

    if destination.exists():
        raise HTTPException(
            status_code=409,
            detail="A document with this filename already exists",
        )

    content = await file.read(MAX_UPLOAD_BYTES + 1)

    if not content:
        raise HTTPException(status_code=400, detail="Document is empty")

    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Document exceeds the 5 MB upload limit",
        )

    try:
        content.decode("utf-8")
        destination.write_bytes(content)
        result = rag_pipeline.add_document(destination)
    except UnicodeDecodeError:
        destination.unlink(missing_ok=True)
        raise HTTPException(
            status_code=400,
            detail="Document must use UTF-8 text encoding",
        )
    except Exception:
        destination.unlink(missing_ok=True)
        raise

    return {
        "filename": filename,
        "status": "indexed",
        "chunk_count": result["chunk_count"],
    }


@router.get("/documents")
def list_documents():
    return {"documents": rag_pipeline.list_documents()}
