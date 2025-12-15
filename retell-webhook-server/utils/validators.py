"""
Webhook payload validation for Retell AI webhooks.
Ensures incoming data meets expected format before processing.
"""

from typing import Tuple, Optional, List


def validate_webhook_payload(payload: dict) -> Tuple[bool, Optional[str], List[str]]:
    """
    Validate the incoming Retell webhook payload.

    Args:
        payload: The webhook payload dictionary

    Returns:
        Tuple of (is_valid, error_message, warnings)
    """
    warnings = []

    # Check if payload exists
    if not payload:
        return False, "Empty payload received", warnings

    # Check for event type
    event = payload.get("event")
    if not event:
        return False, "Missing 'event' field in payload", warnings

    # We only process call_ended events
    if event != "call_ended":
        return False, f"Unsupported event type: {event}. Only 'call_ended' is supported.", warnings

    # Check for call data
    call_data = payload.get("call")
    if not call_data:
        return False, "Missing 'call' field in payload", warnings

    # Validate required fields
    required_fields = ["call_id", "from_number", "to_number"]
    missing_fields = [field for field in required_fields if not call_data.get(field)]

    if missing_fields:
        return False, f"Missing required fields: {', '.join(missing_fields)}", warnings

    # Check for optional but expected fields
    optional_fields = [
        "direction", "call_status", "start_timestamp", "end_timestamp",
        "duration_ms", "transcript", "call_analysis"
    ]
    missing_optional = [field for field in optional_fields if field not in call_data]
    if missing_optional:
        warnings.append(f"Missing optional fields: {', '.join(missing_optional)}")

    # Validate call_analysis structure if present
    call_analysis = call_data.get("call_analysis", {})
    if call_analysis:
        custom_data = call_analysis.get("custom_analysis_data", {})
        if not custom_data:
            warnings.append("Missing custom_analysis_data in call_analysis")
        else:
            expected_custom = ["division", "escalation_required", "caller_sentiment", "action_items"]
            missing_custom = [field for field in expected_custom if field not in custom_data]
            if missing_custom:
                warnings.append(f"Missing custom analysis fields: {', '.join(missing_custom)}")

    return True, None, warnings


def validate_content_type(content_type: str) -> Tuple[bool, Optional[str]]:
    """
    Validate the Content-Type header.

    Args:
        content_type: The Content-Type header value

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not content_type:
        return False, "Missing Content-Type header"

    if "application/json" not in content_type.lower():
        return False, f"Invalid Content-Type: {content_type}. Expected application/json"

    return True, None


def sanitize_phone_number(phone: str) -> str:
    """
    Sanitize and format phone number for display.

    Args:
        phone: Raw phone number string

    Returns:
        Formatted phone number
    """
    if not phone:
        return "Unknown"

    # Remove any non-digit characters except +
    import re
    cleaned = re.sub(r'[^\d+]', '', phone)

    # Ensure it starts with +
    if not cleaned.startswith('+'):
        cleaned = '+' + cleaned

    return cleaned


def truncate_for_log(text: str, max_length: int = 100) -> str:
    """
    Truncate text for safe logging.

    Args:
        text: Text to truncate
        max_length: Maximum length

    Returns:
        Truncated text with ellipsis if needed
    """
    if not text:
        return ""

    if len(text) <= max_length:
        return text

    return text[:max_length] + "..."
