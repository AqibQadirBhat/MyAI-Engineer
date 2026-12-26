from __future__ import annotations

import os
import re

from dataclasses import asdict
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, HTTPException, UploadFile, File

from app.ai.mock import MockProvider
from app.ai.models import OpenAIProvider
from app.agent.chat_router import route_chat_tool
from app.agent.engine import AgentEngine
from app.agent.planner import PlanningError
from app.api.schemas import (
    AgentRunRequest,
    CalculatorRequest,
    ChatRequest,
    ChatResponse,
    NaturalLanguageAgentRequest,
)
from app.memory.store import MemoryStore
from app.tools.calculator import CalculatorTool
from app.tools.project_intelligence import ProjectIntelligenceTool
from app.tools.workspace import (
    ListFilesTool,
    ReadFileTool,
    WriteFileTool,
    RunCommandTool,
)
from app.tools.registry import ToolRegistry
from app.rag.pipeline import RAGPipeline
from app.rag.store import DEFAULT_DB_PATH
from app.rag.answerer import GroundedAnswerer
from app.agent.trace_store import TraceStore

from app.ai.factory import create_ai_provider_chain
from app.ai.factory import create_ai_provider
from app.ai.health import ProviderHealthManager

router = APIRouter()

trace_store = TraceStore()

registry = ToolRegistry()
registry.register(CalculatorTool())
registry.register(ProjectIntelligenceTool())
registry.register(ListFilesTool())
registry.register(ReadFileTool())
registry.register(WriteFileTool())
registry.register(RunCommandTool())

# External AI calls remain disabled unless explicitly enabled.
ai_provider = create_ai_provider_chain()
agent_engine = AgentEngine(registry, provider=ai_provider)

chat_provider = MockProvider()
memory_store = MemoryStore()
rag_pipeline = RAGPipeline(DEFAULT_DB_PATH)

answer_engine = GroundedAnswerer(
    rag_pipeline.retriever,
    provider=chat_provider,
)


def extract_calculation(message: str) -> str | None:
    """Recognize simple arithmetic requests without an AI API."""

    pattern = (
        r"^\s*(?:(?:please\s+)?(?:calculate|compute|what\s+is)\s+)?"
        r"(-?\d+(?:\.\d+)?)\s*"
        r"(multiplied\s+by|divided\s+by|plus|minus|times|over|[+*/x-])"
        r"\s*(-?\d+(?:\.\d+)?)\s*[?.!]*\s*$"
    )

    match = re.fullmatch(pattern, message, re.IGNORECASE)

    if not match:
        return None

    left, operator_text, right = match.groups()

    operators = {
        "multiplied by": "*",
        "divided by": "/",
        "plus": "+",
        "minus": "-",
        "times": "*",
        "over": "/",
        "x": "*",
    }

    symbol = operators.get(operator_text.lower(), operator_text)

    return f"{left} {symbol} {right}"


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

    expression = extract_calculation(request.message)

    if expression is not None:
        try:
            result = registry.execute(
                "calculator",
                expression=expression,
            )
            if isinstance(result, dict) and "result" in result:
                result = result["result"]
        except (
            SyntaxError,
            ValueError,
            ZeroDivisionError,
            OverflowError,
        ):
            raise HTTPException(
                status_code=400,
                detail="Invalid arithmetic expression.",
            )

        response = f"{expression} = {result}"
        sources = []
        used_knowledge = False

    else:
        tool_response = route_chat_tool(request.message, registry)

        if tool_response is not None:
            memory_store.save_message(
                conversation_id,
                "assistant",
                tool_response,
            )
            return ChatResponse(
                conversation_id=conversation_id,
                response=tool_response,
                sources=[],
                used_knowledge=False,
            )

        answer_result = answer_engine.answer(request.message)

        if answer_result.used_knowledge:
            response = answer_result.answer
            sources = answer_result.sources
            used_knowledge = True
        else:
            response = chat_provider.generate(
                f"You are MyAIEngineer.\n\nUser: {request.message}"
            )
            sources = []
            used_knowledge = False

    memory_store.save_message(
        conversation_id,
        "assistant",
        response,
    )

    return ChatResponse(
        conversation_id=conversation_id,
        response=response,
        sources=sources,
        used_knowledge=used_knowledge,
    )


@router.get("/chat/{conversation_id}")
def get_conversation(
    conversation_id: str,
) -> dict[str, object]:
    messages = memory_store.get_messages(conversation_id)

    return {
        "conversation_id": conversation_id,
        "messages": messages,
    }


UPLOAD_DIR = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "uploads"
)

MAX_UPLOAD_BYTES = 5 * 1024 * 1024


@router.post("/documents/upload")
async def upload_document(
    file: UploadFile = File(...),
) -> dict[str, object]:

    filename = Path(file.filename or "").name

    if not filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required",
        )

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
        raise HTTPException(
            status_code=400,
            detail="Document is empty",
        )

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
def list_documents() -> dict[str, object]:
    return {
        "documents": rag_pipeline.list_documents()
    }


@router.post("/agent/run")
def run_agent(request: AgentRunRequest) -> dict[str, object]:
    try:
        result = agent_engine.run(
            goal=request.goal,
            actions=request.actions,
        )
    except PlanningError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    if result.trace is not None:
        trace_store.save(result.trace)

    return asdict(result)


@router.get("/agent/traces")
def list_agent_traces(limit: int = 20) -> dict[str, object]:
    try:
        traces = trace_store.list_recent(limit=limit)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {"traces": traces}


@router.get("/agent/traces/{trace_id}")
def get_agent_trace(trace_id: str) -> dict[str, object]:
    trace = trace_store.get(trace_id)

    if trace is None:
        raise HTTPException(status_code=404, detail="Trace not found")

    return {"trace": trace}


@router.post("/agent/run-natural-language")
def run_natural_language_agent(
    request: NaturalLanguageAgentRequest,
) -> dict[str, object]:
    if agent_engine.ai_planner is None:
        raise HTTPException(
            status_code=503,
            detail=(
                "AI planning provider is not enabled. "
                "Configure a provider before using natural-language execution."
            ),
        )

    try:
        result = agent_engine.run_natural_language(request.goal)
    except PlanningError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    return asdict(result)


@router.get("/health/providers")
def provider_health() -> dict:
    try:
        provider = create_ai_provider()
        result = ProviderHealthManager().check(provider)

        return {
            "provider": result.to_dict()
        }

    except Exception as exc:
        return {
            "provider": {
                "name": "unknown",
                "status": "error",
                "details": str(exc),
            }
        }
