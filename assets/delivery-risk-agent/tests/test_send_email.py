"""Unit tests for the send_email tool."""
import os
import pytest
from unittest.mock import patch, MagicMock


def test_send_email_no_smtp_host():
    """When SMTP_HOST is not set, return an error message without raising."""
    from app.send_email_tool import send_email
    with patch.dict(os.environ, {}, clear=True):
        result = send_email.invoke({
            "recipient": "procurement@example.com",
            "subject": "[URGENT] Test",
            "body": "Test body"
        })
    assert "SMTP server is not configured" in result or "not configured" in result.lower()


def test_send_email_with_smtp_success():
    """When SMTP is configured and sendmail succeeds, return confirmation."""
    from app.send_email_tool import send_email
    with patch.dict(os.environ, {
        "SMTP_HOST": "smtp.example.com",
        "SMTP_PORT": "587",
        "SMTP_USER": "user@example.com",
        "SMTP_PASSWORD": "secret",
        "EMAIL_SENDER": "agent@example.com"
    }):
        with patch("smtplib.SMTP") as mock_smtp_cls:
            mock_server = MagicMock()
            mock_smtp_cls.return_value.__enter__.return_value = mock_server
            result = send_email.invoke({
                "recipient": "procurement@example.com",
                "subject": "[URGENT] Unfulfillable Lines",
                "body": "Sales Order 1000001 has 2 Top Urgent lines."
            })
    assert "sent" in result.lower() or "successfully" in result.lower()


def test_send_email_smtp_failure():
    """When SMTP raises an exception, return a descriptive error."""
    from app.send_email_tool import send_email
    with patch.dict(os.environ, {"SMTP_HOST": "smtp.example.com"}):
        with patch("smtplib.SMTP", side_effect=ConnectionRefusedError("Connection refused")):
            result = send_email.invoke({
                "recipient": "procurement@example.com",
                "subject": "Test",
                "body": "Test"
            })
    assert "failed" in result.lower() or "error" in result.lower()
