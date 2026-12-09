from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from time import perf_counter
from typing import Any
from uuid import uuid4


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class ExecutionEvent:
    event_id: str
    event_type: str
    component: str
    status: str
    timestamp: str
    duration_ms: float | None = None
    message: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class ExecutionTrace:
    """Record structured events during an agent execution."""

    def __init__(self, trace_id: str | None = None):
        self.trace_id = trace_id or str(uuid4())
        self.started_at = utc_now()
        self._start_time = perf_counter()
        self.completed_at: str | None = None
        self.status = "running"
        self.events: list[ExecutionEvent] = []
        self._finished_elapsed: float | None = None

    def record(
        self,
        event_type: str,
        component: str,
        status: str,
        *,
        duration_ms: float | None = None,
        message: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> ExecutionEvent:
        event = ExecutionEvent(
            event_id=str(uuid4()),
            event_type=event_type,
            component=component,
            status=status,
            timestamp=utc_now(),
            duration_ms=duration_ms,
            message=message,
            metadata=metadata or {},
        )
        self.events.append(event)
        return event

    def finish(self, status: str = "completed") -> None:
        if status not in {"completed", "failed"}:
            raise ValueError("Invalid execution status")

        self._finished_elapsed = perf_counter() - self._start_time
        self.status = status
        self.completed_at = utc_now()

    @property
    def duration_ms(self) -> float:
        elapsed = (
            self._finished_elapsed
            if self._finished_elapsed is not None
            else perf_counter() - self._start_time
        )
        return round(elapsed * 1000, 3)

    def to_dict(self) -> dict[str, Any]:
        return {
            "trace_id": self.trace_id,
            "status": self.status,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "duration_ms": self.duration_ms,
            "event_count": len(self.events),
            "events": [asdict(event) for event in self.events],
        }
