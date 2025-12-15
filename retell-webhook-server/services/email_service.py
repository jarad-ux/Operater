"""
Email service using Resend for sending call report emails.
"""

import resend
from typing import List, Optional
from config import Config
from utils.logger import get_logger

logger = get_logger("retell_webhook.email")


class EmailService:
    """Handles sending emails via Resend API."""

    def __init__(self):
        """Initialize the email service with Resend API key."""
        self.api_key = Config.RESEND_API_KEY
        self.from_email = Config.RESEND_FROM_EMAIL
        self.recipients = Config.EMAIL_RECIPIENTS

        if self.api_key:
            resend.api_key = self.api_key
        else:
            logger.warning("RESEND_API_KEY not configured - emails will not be sent")

    def is_configured(self) -> bool:
        """Check if email service is properly configured."""
        return bool(self.api_key)

    def send_call_report(
        self,
        subject: str,
        plain_text: str,
        html_content: str,
        recipients: Optional[List[str]] = None
    ) -> dict:
        """
        Send a call report email.

        Args:
            subject: Email subject line
            plain_text: Plain text version of email
            html_content: HTML version of email
            recipients: Optional list of recipients (defaults to config)

        Returns:
            dict with 'success' boolean and 'message' or 'error'
        """
        if not self.is_configured():
            return {
                "success": False,
                "error": "Email service not configured - missing RESEND_API_KEY"
            }

        to_addresses = recipients or self.recipients

        if not to_addresses:
            return {
                "success": False,
                "error": "No email recipients configured"
            }

        try:
            logger.info(f"Sending email to {len(to_addresses)} recipients: {subject}")

            params = {
                "from": f"Go Eco Call Alerts <{self.from_email}>",
                "to": to_addresses,
                "subject": subject,
                "text": plain_text,
                "html": html_content
            }

            response = resend.Emails.send(params)

            logger.info(f"Email sent successfully. ID: {response.get('id', 'unknown')}")

            return {
                "success": True,
                "message": f"Email sent to {len(to_addresses)} recipients",
                "email_id": response.get("id")
            }

        except resend.exceptions.ResendError as e:
            logger.error(f"Resend API error: {str(e)}")
            return {
                "success": False,
                "error": f"Resend API error: {str(e)}"
            }
        except Exception as e:
            logger.error(f"Failed to send email: {str(e)}", exc_info=True)
            return {
                "success": False,
                "error": f"Email send failed: {str(e)}"
            }

    def send_test_email(self) -> dict:
        """
        Send a test email to verify configuration.

        Returns:
            dict with 'success' boolean and 'message' or 'error'
        """
        subject = "Go Eco Webhook Server - Test Email"
        plain_text = """
This is a test email from the Go Eco Retell Webhook Server.

If you received this email, your email configuration is working correctly.

Configuration:
- Resend API: Connected
- Recipients: {}
        """.format(", ".join(self.recipients))

        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
</head>
<body style="font-family: Arial, sans-serif; padding: 20px;">
    <div style="max-width: 600px; margin: 0 auto; background: #f5f5f5; padding: 30px; border-radius: 8px;">
        <h1 style="color: #2d5016;">&#10004; Test Email Successful</h1>
        <p>This is a test email from the Go Eco Retell Webhook Server.</p>
        <p>If you received this email, your email configuration is working correctly.</p>
        <hr style="border: none; border-top: 1px solid #ddd; margin: 20px 0;">
        <p style="color: #666; font-size: 12px;">
            <strong>Configuration:</strong><br>
            Resend API: Connected<br>
            Recipients: {", ".join(self.recipients)}
        </p>
    </div>
</body>
</html>
"""

        return self.send_call_report(subject, plain_text, html_content)
