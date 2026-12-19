"""
Send Email Tool — outbound-only email escalation for Top Urgent delivery risk lines.
This tool sends an email notification to the Procurement Team.
It is read-only from SAP's perspective (no SAP records are modified).
"""
import logging
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from langchain_core.tools import tool

logger = logging.getLogger(__name__)


@tool
def send_email(recipient: str, subject: str, body: str) -> str:
    """Send an escalation email to the Procurement Team for Top Urgent delivery risk lines.

    This tool is outbound-only. It does NOT modify any SAP records.
    Human confirmation is required before calling this tool.

    Args:
        recipient: Email address of the recipient (e.g., procurement@example.com)
        subject: Email subject line
        body: Email body text

    Returns:
        Confirmation message or error description
    """
    smtp_host = os.environ.get("SMTP_HOST", "")
    smtp_port = int(os.environ.get("SMTP_PORT", "587"))
    smtp_user = os.environ.get("SMTP_USER", "")
    smtp_password = os.environ.get("SMTP_PASSWORD", "")
    sender = os.environ.get("EMAIL_SENDER", smtp_user or "noreply@delivery-risk-agent.local")

    if not smtp_host:
        logger.warning("[M5.missed]: SMTP_HOST not configured — email not sent")
        return (
            "Email could not be sent: SMTP server is not configured. "
            "Please set the SMTP_HOST environment variable and retry."
        )

    try:
        msg = MIMEMultipart()
        msg["From"] = sender
        msg["To"] = recipient
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain"))

        with smtplib.SMTP(smtp_host, smtp_port) as server:
            server.ehlo()
            if smtp_port == 587:
                server.starttls()
            if smtp_user and smtp_password:
                server.login(smtp_user, smtp_password)
            server.sendmail(sender, recipient, msg.as_string())

        logger.info("[M5.achieved]: Escalation email sent to %s", recipient)
        return f"Escalation email successfully sent to {recipient}."

    except Exception as exc:
        logger.error("[M5.missed]: Failed to send escalation email — %s", str(exc))
        return f"Failed to send email: {str(exc)}"
