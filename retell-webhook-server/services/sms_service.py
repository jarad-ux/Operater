"""
SMS service using Twilio for sending escalation alerts.
"""

from twilio.rest import Client
from twilio.base.exceptions import TwilioRestException
from typing import List, Optional, Dict
from config import Config
from utils.logger import get_logger

logger = get_logger("retell_webhook.sms")


class SMSService:
    """Handles sending SMS messages via Twilio API."""

    def __init__(self):
        """Initialize the SMS service with Twilio credentials."""
        self.account_sid = Config.TWILIO_ACCOUNT_SID
        self.auth_token = Config.TWILIO_AUTH_TOKEN
        self.from_number = Config.TWILIO_FROM_NUMBER
        self.recipients = Config.SMS_RECIPIENTS

        self.client = None
        if self.is_configured():
            try:
                self.client = Client(self.account_sid, self.auth_token)
                logger.info("Twilio client initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize Twilio client: {e}")
        else:
            logger.warning("Twilio not configured - SMS alerts will not be sent")

    def is_configured(self) -> bool:
        """Check if SMS service is properly configured."""
        return all([
            self.account_sid,
            self.auth_token,
            self.from_number
        ])

    def send_escalation_alert(
        self,
        message: str,
        recipients: Optional[List[Dict[str, str]]] = None
    ) -> dict:
        """
        Send escalation SMS alert to all configured recipients.

        Args:
            message: The SMS message to send
            recipients: Optional list of recipient dicts with 'name' and 'phone'

        Returns:
            dict with 'success' boolean, 'results' list, and summary
        """
        if not self.is_configured():
            return {
                "success": False,
                "error": "SMS service not configured - missing Twilio credentials"
            }

        if not self.client:
            return {
                "success": False,
                "error": "Twilio client not initialized"
            }

        to_recipients = recipients or self.recipients

        if not to_recipients:
            return {
                "success": False,
                "error": "No SMS recipients configured"
            }

        results = []
        success_count = 0
        fail_count = 0

        for recipient in to_recipients:
            name = recipient.get("name", "Unknown")
            phone = recipient.get("phone")

            if not phone:
                results.append({
                    "name": name,
                    "success": False,
                    "error": "No phone number provided"
                })
                fail_count += 1
                continue

            try:
                logger.info(f"Sending escalation SMS to {name} at {phone}")

                sms = self.client.messages.create(
                    body=message,
                    from_=self.from_number,
                    to=phone
                )

                logger.info(f"SMS sent to {name}. SID: {sms.sid}")

                results.append({
                    "name": name,
                    "phone": phone,
                    "success": True,
                    "message_sid": sms.sid,
                    "status": sms.status
                })
                success_count += 1

            except TwilioRestException as e:
                logger.error(f"Twilio error sending to {name}: {e.msg}")
                results.append({
                    "name": name,
                    "phone": phone,
                    "success": False,
                    "error": f"Twilio error: {e.msg}"
                })
                fail_count += 1

            except Exception as e:
                logger.error(f"Failed to send SMS to {name}: {str(e)}", exc_info=True)
                results.append({
                    "name": name,
                    "phone": phone,
                    "success": False,
                    "error": str(e)
                })
                fail_count += 1

        return {
            "success": fail_count == 0,
            "partial_success": success_count > 0 and fail_count > 0,
            "results": results,
            "summary": f"Sent: {success_count}, Failed: {fail_count}"
        }

    def send_single_sms(self, to_number: str, message: str) -> dict:
        """
        Send a single SMS message.

        Args:
            to_number: Recipient phone number
            message: The SMS message

        Returns:
            dict with 'success' boolean and details
        """
        if not self.is_configured():
            return {
                "success": False,
                "error": "SMS service not configured"
            }

        if not self.client:
            return {
                "success": False,
                "error": "Twilio client not initialized"
            }

        try:
            sms = self.client.messages.create(
                body=message,
                from_=self.from_number,
                to=to_number
            )

            logger.info(f"SMS sent to {to_number}. SID: {sms.sid}")

            return {
                "success": True,
                "message_sid": sms.sid,
                "status": sms.status
            }

        except TwilioRestException as e:
            logger.error(f"Twilio error: {e.msg}")
            return {
                "success": False,
                "error": f"Twilio error: {e.msg}"
            }
        except Exception as e:
            logger.error(f"SMS send failed: {str(e)}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }

    def send_test_sms(self) -> dict:
        """
        Send a test SMS to verify configuration.

        Returns:
            dict with 'success' boolean and details
        """
        test_message = """Go Eco Webhook Server - Test SMS

Your SMS configuration is working correctly.

This is a test message."""

        return self.send_escalation_alert(test_message)
