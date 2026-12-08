from typing import Any

from pydantic import BaseModel, Field


class CalculatorRequest(BaseModel):
    expression: str = Field(
        min_length=1,
        max_length=200,
        description="Arithmetic expression to calculate.",
    )


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    conversation_id: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
    )


class ChatResponse(BaseModel):
    conversation_id: str
    response: str
    sources: list[str] = Field(default_factory=list)
    used_knowledge: bool = False


class AgentRunRequest(BaseModel):
    goal: str = Field(min_length=1, max_length=1000)
    actions: list[dict[str, Any]] = Field(min_length=1, max_length=10)



class NaturalLanguageAgentRequest(BaseModel):
    goal: str = Field(min_length=1, max_length=1000)
