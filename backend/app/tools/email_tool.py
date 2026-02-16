"""Email tool for MCP chat application.

This tool sends emails (mock implementation for demo purposes).
It requires human approval before execution to demonstrate the HITL pattern.
"""
import logging
from app.tools.base import BaseTool

logger = logging.getLogger(__name__)


class SendEmailTool(BaseTool):
    """Send email tool that requires human approval.

    This is a mock email tool for demonstration purposes.
    In production, this would connect to an SMTP server or email API.
    """

    @property
    def name(self) -> str:
        """Tool name."""
        return "send_email"

    @property
    def description(self) -> str:
        """Tool description."""
        return "Send an email to a recipient. Requires human approval before sending."

    @property
    def input_schema(self) -> dict:
        """JSON Schema for tool input parameters."""
        return {
            "type": "object",
            "properties": {
                "to": {
                    "type": "string",
                    "description": "Email recipient address",
                },
                "subject": {
                    "type": "string",
                    "description": "Email subject line",
                },
                "body": {
                    "type": "string",
                    "description": "Email body content",
                },
            },
            "required": ["to", "subject", "body"],
        }

    @property
    def requires_approval(self) -> bool:
        """This tool requires human approval."""
        return True

    async def execute(self, to: str, subject: str, body: str, **kwargs) -> dict:
        """Send an email (mock implementation).

        Args:
            to: Email recipient address
            subject: Email subject line
            body: Email body content

        Returns:
            Mock email sending result
        """
        # Log the email send attempt
        logger.info(f"Sending email (mock): to={to}, subject={subject}")

        # In production, you would use SMTP or an email API here
        # For example:
        # import smtplib
        # from email.message import EmailMessage
        #
        # msg = EmailMessage()
        # msg['From'] = 'noreply@example.com'
        # msg['To'] = to
        # msg['Subject'] = subject
        # msg.set_content(body)
        #
        # smtp_server = smtplib.SMTP('smtp.example.com', 587)
        # smtp_server.send_message(msg)
        # smtp_server.quit()

        # Mock implementation - just return success
        return {
            "success": True,
            "to": to,
            "subject": subject,
            "body_preview": body[:100] + "..." if len(body) > 100 else body,
            "message": "Email sent successfully (mock implementation)",
        }
