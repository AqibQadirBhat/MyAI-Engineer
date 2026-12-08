from app.agent.observability import ExecutionTrace


def test_trace_initialization():
    trace = ExecutionTrace()

    assert trace.trace_id
    assert trace.status == "running"
    assert trace.events == []


def test_trace_records_events():
    trace = ExecutionTrace()

    event = trace.record(
        "provider_attempt",
        "ai_provider",
        "success",
        duration_ms=125.5,
        message="Mock provider completed",
    )

    assert event.event_type == "provider_attempt"
    assert event.component == "ai_provider"
    assert event.status == "success"
    assert len(trace.events) == 1


def test_trace_finishes():
    trace = ExecutionTrace()
    trace.finish("completed")

    assert trace.status == "completed"
    assert trace.completed_at is not None


def test_trace_serialization():
    trace = ExecutionTrace(trace_id="test-trace")
    trace.record("tool_execution", "calculator", "success")
    trace.finish()

    result = trace.to_dict()

    assert result["trace_id"] == "test-trace"
    assert result["event_count"] == 1
    assert result["events"][0]["component"] == "calculator"
    assert result["status"] == "completed"


def test_trace_rejects_invalid_status():
    trace = ExecutionTrace()

    try:
        trace.finish("unknown")
    except ValueError:
        pass
    else:
        raise AssertionError("Invalid status should be rejected")


def test_finished_trace_duration_is_stable():
    trace = ExecutionTrace()
    trace.finish()

    first_duration = trace.duration_ms
    second_duration = trace.duration_ms

    assert first_duration == second_duration
