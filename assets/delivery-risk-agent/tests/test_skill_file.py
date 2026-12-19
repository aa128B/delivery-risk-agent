"""Tests verifying the delivery-risk-evaluation runtime skill file exists and is well-formed."""
import os
import pytest


SKILL_PATH = os.path.join(
    os.path.dirname(__file__),
    "..",
    "app",
    "skills",
    "delivery-risk-evaluation",
    "SKILL.md"
)


def test_skill_file_exists():
    """The delivery-risk-evaluation SKILL.md must exist."""
    assert os.path.isfile(SKILL_PATH), f"SKILL.md not found at {SKILL_PATH}"


def test_skill_has_frontmatter():
    """SKILL.md must have YAML frontmatter with name and description."""
    with open(SKILL_PATH) as f:
        content = f.read()
    assert content.startswith("---"), "SKILL.md must start with YAML frontmatter (---)"
    assert "name:" in content
    assert "description:" in content


def test_skill_has_risk_classification():
    """SKILL.md must define the risk classification reference."""
    with open(SKILL_PATH) as f:
        content = f.read()
    assert "No Risk" in content
    assert "Top Urgent" in content
    assert "At Risk" in content


def test_skill_has_milestone_logs():
    """SKILL.md must include milestone log statements M1 through M5."""
    with open(SKILL_PATH) as f:
        content = f.read()
    for milestone in ["M1", "M2", "M3", "M4", "M5"]:
        assert milestone in content, f"Missing milestone {milestone} in SKILL.md"


def test_skill_has_read_only_guardrail():
    """SKILL.md must explicitly state the read-only guardrail."""
    with open(SKILL_PATH) as f:
        content = f.read()
    assert "Read-Only Guardrail" in content or "NEVER" in content
