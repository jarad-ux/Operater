"""
Retell AI Webhook Server for Go Eco Climate Control.

This Flask application receives webhook notifications from Retell AI
when calls complete, and sends email reports and SMS escalation alerts.
"""

import threading
from datetime import datetime
from flask import Flask, request, jsonify

from config import Config
from utils.logger import setup_logger, log_webhook_payload, log_call_summary
from utils.validators import validate_webhook_payload, validate_content_type
from services.formatter import CallDataFormatter
from services.email_service import EmailService
from services.sms_service import SMSService

# Initialize Flask app
app = Flask(__name__)

# Setup logging
logger = setup_logger("retell_webhook", Config.LOG_LEVEL)

# Initialize services
email_service = EmailService()
sms_service = SMSService()


def process_notifications(formatter: CallDataFormatter):
    """
    Process and send notifications in a background thread.

    Args:
        formatter: CallDataFormatter instance with parsed call data
    """
    call_data = formatter.to_dict()
    call_id = call_data.get("call_id_short", "unknown")

    # Always send email
    try:
        logger.info(f"[{call_id}] Sending email notification...")
        email_result = email_service.send_call_report(
            subject=formatter.generate_email_subject(),
            plain_text=formatter.generate_plain_text_email(),
            html_content=formatter.generate_html_email()
        )

        if email_result.get("success"):
            logger.info(f"[{call_id}] Email sent successfully")
        else:
            logger.error(f"[{call_id}] Email failed: {email_result.get('error')}")

    except Exception as e:
        logger.error(f"[{call_id}] Email error: {str(e)}", exc_info=True)

    # Send SMS only if escalation needed
    if formatter.needs_escalation_sms():
        try:
            logger.info(f"[{call_id}] ESCALATION TRIGGERED - Sending SMS alerts...")
            sms_result = sms_service.send_escalation_alert(
                message=formatter.generate_sms_message()
            )

            if sms_result.get("success"):
                logger.info(f"[{call_id}] SMS alerts sent: {sms_result.get('summary')}")
            elif sms_result.get("partial_success"):
                logger.warning(f"[{call_id}] SMS partially sent: {sms_result.get('summary')}")
            else:
                logger.error(f"[{call_id}] SMS failed: {sms_result.get('error')}")

        except Exception as e:
            logger.error(f"[{call_id}] SMS error: {str(e)}", exc_info=True)
    else:
        logger.info(f"[{call_id}] No escalation needed - skipping SMS")


@app.route("/")
def index():
    """Landing page with server status."""
    return jsonify({
        "service": "Go Eco Retell Webhook Server",
        "status": "running",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "webhook": "/webhook/retell"
        },
        "configuration": {
            "email_configured": email_service.is_configured(),
            "sms_configured": sms_service.is_configured(),
            "email_recipients": len(Config.EMAIL_RECIPIENTS),
            "sms_recipients": len(Config.SMS_RECIPIENTS)
        }
    })


@app.route("/health")
def health():
    """Health check endpoint for monitoring."""
    config_errors = Config.validate()

    return jsonify({
        "status": "healthy" if not config_errors else "degraded",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "services": {
            "email": {
                "configured": email_service.is_configured(),
                "provider": "Resend"
            },
            "sms": {
                "configured": sms_service.is_configured(),
                "provider": "Twilio"
            }
        },
        "config_warnings": config_errors if config_errors else None
    })


@app.route("/webhook/retell", methods=["POST"])
def retell_webhook():
    """
    Main webhook endpoint for Retell AI call completion events.

    Receives call data, sends email notifications for all calls,
    and sends SMS alerts for escalations only.
    """
    request_id = datetime.utcnow().strftime("%H%M%S%f")[:10]
    logger.info(f"[{request_id}] Webhook request received")

    # Validate Content-Type
    content_type = request.headers.get("Content-Type", "")
    ct_valid, ct_error = validate_content_type(content_type)
    if not ct_valid:
        logger.warning(f"[{request_id}] Invalid content type: {ct_error}")
        # Still try to process - some clients send wrong headers
        # return jsonify({"error": ct_error}), 400

    # Parse JSON payload
    try:
        payload = request.get_json(force=True, silent=True)
        if payload is None:
            logger.error(f"[{request_id}] Failed to parse JSON payload")
            return jsonify({"status": "error", "message": "Invalid JSON"}), 400
    except Exception as e:
        logger.error(f"[{request_id}] JSON parse error: {str(e)}")
        return jsonify({"status": "error", "message": "Invalid JSON"}), 400

    # Log payload (truncated for large data)
    log_webhook_payload(logger, payload)

    # Validate payload structure
    is_valid, error_message, warnings = validate_webhook_payload(payload)

    if warnings:
        for warning in warnings:
            logger.warning(f"[{request_id}] {warning}")

    if not is_valid:
        logger.error(f"[{request_id}] Payload validation failed: {error_message}")
        # Return 200 anyway to prevent Retell retries
        return jsonify({
            "status": "received",
            "message": f"Payload validation warning: {error_message}"
        }), 200

    # Parse call data
    try:
        formatter = CallDataFormatter(payload)
        call_data = formatter.to_dict()

        # Log summary
        log_call_summary(logger, call_data)

    except Exception as e:
        logger.error(f"[{request_id}] Failed to parse call data: {str(e)}", exc_info=True)
        return jsonify({
            "status": "received",
            "message": "Call data parsing error"
        }), 200

    # Process notifications in background thread
    # This allows us to return 200 to Retell immediately
    thread = threading.Thread(
        target=process_notifications,
        args=(formatter,),
        daemon=True
    )
    thread.start()

    logger.info(f"[{request_id}] Webhook processed - notifications queued")

    return jsonify({
        "status": "success",
        "message": "Webhook received and processing",
        "call_id": call_data.get("call_id_short"),
        "escalation_triggered": call_data.get("needs_escalation", False)
    }), 200


@app.route("/test/email", methods=["POST"])
def test_email():
    """Test endpoint to verify email configuration."""
    logger.info("Test email requested")

    result = email_service.send_test_email()

    return jsonify({
        "test": "email",
        "result": result
    }), 200 if result.get("success") else 500


@app.route("/test/sms", methods=["POST"])
def test_sms():
    """Test endpoint to verify SMS configuration."""
    logger.info("Test SMS requested")

    result = sms_service.send_test_sms()

    return jsonify({
        "test": "sms",
        "result": result
    }), 200 if result.get("success") else 500


@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return jsonify({
        "error": "Not Found",
        "message": "The requested endpoint does not exist"
    }), 404


@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors."""
    logger.error(f"Internal server error: {str(error)}", exc_info=True)
    return jsonify({
        "error": "Internal Server Error",
        "message": "An unexpected error occurred"
    }), 500


if __name__ == "__main__":
    # Log startup configuration
    logger.info("=" * 60)
    logger.info("Go Eco Retell Webhook Server Starting...")
    logger.info("=" * 60)

    config_errors = Config.validate()
    if config_errors:
        logger.warning("Configuration warnings:")
        for error in config_errors:
            logger.warning(f"  - {error}")
    else:
        logger.info("All configuration validated successfully")

    logger.info(f"Email service: {'configured' if email_service.is_configured() else 'NOT CONFIGURED'}")
    logger.info(f"SMS service: {'configured' if sms_service.is_configured() else 'NOT CONFIGURED'}")
    logger.info(f"Email recipients: {len(Config.EMAIL_RECIPIENTS)}")
    logger.info(f"SMS recipients: {len(Config.SMS_RECIPIENTS)}")
    logger.info("=" * 60)

    # Run development server
    app.run(host="0.0.0.0", port=5000, debug=False)
