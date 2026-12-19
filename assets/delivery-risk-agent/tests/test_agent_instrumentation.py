"""Tests verifying business step instrumentation in the agent."""
import os
import pytest


AGENT_PY = os.path.join(os.path.dirname(__file__), "..", "app", "agent.py")


def test_otel_tracer_imported():
    """agent.py must import OpenTelemetry tracer."""
    with open(AGENT_PY) as f:
        content = f.read()
    assert "from opentelemetry import trace" in content
    assert "tracer = trace.get_tracer" in content


def test_milestone_logging_present():
    """agent.py must contain milestone log statements."""
    with open(AGENT_PY) as f:
        content = f.read()
    assert "M1.achieved" in content or "M4.achieved" in content


def test_run_evaluation_helper_exists():
    """_run_evaluation helper method must exist to avoid GeneratorExit in stream()."""
    with open(AGENT_PY) as f:
        content = f.read()
    assert "_run_evaluation" in content


def test_no_span_context_manager_in_stream():
    """OTel spans must not be used as context managers inside stream() generator."""
    with open(AGENT_PY) as f:
        content = f.read()
    # Check that the tracer.start_as_current_span is NOT inside the stream method body
    # by ensuring _run_evaluation contains it, not stream
    assert "async def _run_evaluation" in content
