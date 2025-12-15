"""
Webhook routes for receiving Retell AI call data.
"""

import threading
from datetime import datetime
from flask import Blueprint, request, jsonify

from models import db
from models.call_log import CallLog
from services.formatter import CallDataFormatter
from services.email_service import EmailService
from services.sms_service import SMSService
from utils.logger import get_logger, log_webhook_payload, log_call_summary
from utils.validators import validate_webhook_payload, validate_content_type

webhook_bp = Blueprint('webhook', __name__)
logger = get_logger('retell_webhook.routes.webhook')

# Initialize services
email_service = EmailService()
sms_service = SMSService()


def process_notifications(call_log: CallLog, formatter: CallDataFormatter, app):
    """
    Process and send notifications in a background thread.

    Args:
        call_log: CallLog database model instance
        formatter: CallDataFormatter instance with parsed call data
        app: Flask application context
    """
    with app.app_context():
        call_id = call_log.call_id_short

        # Send email
        try:
            logger.info(f"[{call_id}] Sending email notification...")
            email_result = email_service.send_call_report(
                subject=formatter.generate_email_subject(),
                plain_text=formatter.generate_plain_text_email(),
                html_content=formatter.generate_html_email()
            )

            if email_result.get("success"):
                logger.info(f"[{call_id}] Email sent successfully")
                call_log.email_sent = True
            else:
                logger.error(f"[{call_id}] Email failed: {email_result.get('error')}")

        except Exception as e:
            logger.error(f"[{call_id}] Email error: {str(e)}", exc_info=True)

        # Send SMS if escalation needed
        if formatter.needs_escalation_sms():
            try:
                logger.info(f"[{call_id}] ESCALATION TRIGGERED - Sending SMS alerts...")
                sms_result = sms_service.send_escalation_alert(
                    message=formatter.generate_sms_message()
                )

                if sms_result.get("success"):
                    logger.info(f"[{call_id}] SMS alerts sent: {sms_result.get('summary')}")
                    call_log.sms_sent = True
                elif sms_result.get("partial_success"):
                    logger.warning(f"[{call_id}] SMS partially sent: {sms_result.get('summary')}")
                    call_log.sms_sent = True
                else:
                    logger.error(f"[{call_id}] SMS failed: {sms_result.get('error')}")

            except Exception as e:
                logger.error(f"[{call_id}] SMS error: {str(e)}", exc_info=True)
        else:
            logger.info(f"[{call_id}] No escalation needed - skipping SMS")

        # Update notification status in database
        try:
            db.session.commit()
        except Exception as e:
            logger.error(f"[{call_id}] Failed to update notification status: {e}")


@webhook_bp.route('/webhook/retell', methods=['POST'])
def retell_webhook():
    """
    Main webhook endpoint for Retell AI call completion events.

    Receives call data, stores in database, sends email notifications,
    and sends SMS alerts for escalations.
    """
    from flask import current_app

    request_id = datetime.utcnow().strftime("%H%M%S%f")[:10]
    logger.info(f"[{request_id}] Webhook request received")

    # Validate Content-Type
    content_type = request.headers.get("Content-Type", "")
    ct_valid, ct_error = validate_content_type(content_type)
    if not ct_valid:
        logger.warning(f"[{request_id}] Invalid content type: {ct_error}")

    # Parse JSON payload
    try:
        payload = request.get_json(force=True, silent=True)
        if payload is None:
            logger.error(f"[{request_id}] Failed to parse JSON payload")
            return jsonify({"status": "error", "message": "Invalid JSON"}), 400
    except Exception as e:
        logger.error(f"[{request_id}] JSON parse error: {str(e)}")
        return jsonify({"status": "error", "message": "Invalid JSON"}), 400

    # Log payload
    log_webhook_payload(logger, payload)

    # Validate payload structure
    is_valid, error_message, warnings = validate_webhook_payload(payload)

    if warnings:
        for warning in warnings:
            logger.warning(f"[{request_id}] {warning}")

    if not is_valid:
        logger.error(f"[{request_id}] Payload validation failed: {error_message}")
        return jsonify({
            "status": "received",
            "message": f"Payload validation warning: {error_message}"
        }), 200

    # Check for duplicate call_id
    call_id = payload.get('call', {}).get('call_id', '')
    existing = CallLog.query.filter_by(call_id=call_id).first()
    if existing:
        logger.warning(f"[{request_id}] Duplicate call_id received: {call_id[:20]}...")
        return jsonify({
            "status": "duplicate",
            "message": "Call already processed"
        }), 200

    # Create database record
    try:
        call_log = CallLog.from_webhook_payload(payload)
        db.session.add(call_log)
        db.session.commit()
        logger.info(f"[{request_id}] Call saved to database: {call_log.call_id_short}")
    except Exception as e:
        logger.error(f"[{request_id}] Failed to save call: {str(e)}", exc_info=True)
        db.session.rollback()
        return jsonify({
            "status": "error",
            "message": "Database error"
        }), 200

    # Parse call data for notifications
    try:
        formatter = CallDataFormatter(payload)
        call_data = formatter.to_dict()
        log_call_summary(logger, call_data)
    except Exception as e:
        logger.error(f"[{request_id}] Failed to parse call data: {str(e)}", exc_info=True)
        return jsonify({
            "status": "received",
            "message": "Call saved but notification parsing failed"
        }), 200

    # Process notifications in background
    thread = threading.Thread(
        target=process_notifications,
        args=(call_log, formatter, current_app._get_current_object()),
        daemon=True
    )
    thread.start()

    logger.info(f"[{request_id}] Webhook processed - notifications queued")

    return jsonify({
        "status": "success",
        "message": "Webhook received and processing",
        "call_id": call_log.call_id_short,
        "escalation_triggered": formatter.needs_escalation_sms()
    }), 200


@webhook_bp.route('/test/email', methods=['POST'])
def test_email():
    """Test endpoint to verify email configuration."""
    logger.info("Test email requested")
    result = email_service.send_test_email()
    return jsonify({
        "test": "email",
        "result": result
    }), 200 if result.get("success") else 500


@webhook_bp.route('/test/sms', methods=['POST'])
def test_sms():
    """Test endpoint to verify SMS configuration."""
    logger.info("Test SMS requested")
    result = sms_service.send_test_sms()
    return jsonify({
        "test": "sms",
        "result": result
    }), 200 if result.get("success") else 500
