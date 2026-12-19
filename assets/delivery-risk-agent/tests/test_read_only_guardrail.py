"""Tests verifying read-only guardrails in the agent system prompt."""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock


def test_system_prompt_contains_no_write_guardrail():
    """The system prompt must explicitly prohibit write operations."""
    from app.agent import get_system_prompt
    prompt = get_system_prompt()
    assert "NEVER" in prompt or "never" in prompt
    assert "write" in prompt.lower() or "modify" in prompt.lower() or "update" in prompt.lower() or "delete" in prompt.lower()


def test_system_prompt_requires_human_confirmation_for_email():
    """The system prompt must require human confirmation before sending email."""
    from app.agent import get_system_prompt
    prompt = get_system_prompt()
    assert "human confirmation" in prompt.lower() or "confirm" in prompt.lower()


def test_system_prompt_loads_delivery_risk_skill():
    """The system prompt must instruct the agent to load the delivery-risk-evaluation skill."""
    from app.agent import get_system_prompt
    prompt = get_system_prompt()
    assert "delivery-risk-evaluation" in prompt


def test_system_prompt_no_hallucination():
    """The system prompt must instruct against data fabrication."""
    from app.agent import get_system_prompt
    prompt = get_system_prompt()
    assert "fabricate" in prompt.lower() or "invent" in prompt.lower() or "guess" in prompt.lower()
