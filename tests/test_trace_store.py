import pytest

from app.agent.trace_store import TraceStore


def sample_trace(trace_id="trace-001", status="completed"):
    return {
        "trace_id": trace_id,
        "status": status,
        "started_at": "2026-12-08T10:00:00+00:00",
        "completed_at": "2026-12-08T10:00:01+00:00",
        "duration_ms": 1000.0,
        "event_count": 2,
        "events": [
            {
                "event_type": "agent_started",
                "component": "agent_engine",
                "status": "success",
            },
            {
                "event_type": "verification",
                "component": "verifier",
                "status": "success",
            },
        ],
    }


def test_trace_store_saves_and_retrieves(tmp_path):
    store = TraceStore(tmp_path / "traces.db")
    trace = sample_trace()

    store.save(trace)

    assert store.get("trace-001") == trace


def test_trace_store_returns_none_for_missing_trace(tmp_path):
    store = TraceStore(tmp_path / "traces.db")

    assert store.get("missing") is None


def test_trace_store_lists_recent_traces(tmp_path):
    store = TraceStore(tmp_path / "traces.db")

    store.save(sample_trace("trace-001"))
    store.save(sample_trace("trace-002"))

    results = store.list_recent(limit=2)

    assert len(results) == 2
    assert results[0]["trace_id"] == "trace-002"


def test_trace_store_updates_existing_trace(tmp_path):
    store = TraceStore(tmp_path / "traces.db")

    store.save(sample_trace(status="running"))
    store.save(sample_trace(status="completed"))

    result = store.get("trace-001")

    assert result["status"] == "completed"


def test_trace_store_rejects_missing_trace_id(tmp_path):
    store = TraceStore(tmp_path / "traces.db")

    with pytest.raises(ValueError):
        store.save({"events": []})


def test_trace_store_rejects_invalid_events(tmp_path):
    store = TraceStore(tmp_path / "traces.db")

    with pytest.raises(ValueError):
        store.save({"trace_id": "trace-001", "events": None})


def test_trace_store_rejects_invalid_limit(tmp_path):
    store = TraceStore(tmp_path / "traces.db")

    with pytest.raises(ValueError):
        store.list_recent(limit=0)
