"""
Logging configuration for Retell Webhook Server.
Provides consistent logging across all modules.
"""

import logging
import sys
from datetime import datetime


class SensitiveDataFilter(logging.Filter):
    """Filter to mask sensitive data in log messages."""

    def filter(self, record):
        """Mask phone numbers and other sensitive data."""
        if hasattr(record, 'msg') and isinstance(record.msg, str):
            # Mask phone numbers (keep first 3 and last 2 digits)
            import re
            record.msg = re.sub(
                r'\+1(\d{3})(\d{4})(\d{2})(\d{2})',
                r'+1\1****\4',
                record.msg
            )
        return True


def setup_logger(name: str = "retell_webhook", level: str = "INFO") -> logging.Logger:
    """
    Set up and configure the application logger.

    Args:
        name: Logger name
        level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)

    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)

    # Prevent duplicate handlers
    if logger.handlers:
        return logger

    # Set log level
    log_level = getattr(logging, level.upper(), logging.INFO)
    logger.setLevel(log_level)

    # Create console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)

    # Create formatter with timestamp
    formatter = logging.Formatter(
        fmt='%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(formatter)

    # Add sensitive data filter
    console_handler.addFilter(SensitiveDataFilter())

    # Add handler to logger
    logger.addHandler(console_handler)

    return logger


def get_logger(name: str = "retell_webhook") -> logging.Logger:
    """
    Get an existing logger or create a new one.

    Args:
        name: Logger name

    Returns:
        Logger instance
    """
    return logging.getLogger(name)


def log_webhook_payload(logger: logging.Logger, payload: dict, max_length: int = 500):
    """
    Log webhook payload with truncation for large data.

    Args:
        logger: Logger instance
        payload: Webhook payload dictionary
        max_length: Maximum length before truncation
    """
    import json

    try:
        payload_str = json.dumps(payload, indent=2)
        if len(payload_str) > max_length:
            truncated = payload_str[:max_length] + f"\n... [truncated, total {len(payload_str)} chars]"
            logger.debug(f"Webhook payload (truncated):\n{truncated}")
        else:
            logger.debug(f"Webhook payload:\n{payload_str}")
    except Exception as e:
        logger.warning(f"Could not serialize payload for logging: {e}")


def log_call_summary(logger: logging.Logger, call_data: dict):
    """
    Log a brief summary of the call for quick reference.

    Args:
        logger: Logger instance
        call_data: Parsed call data dictionary
    """
    call_id = call_data.get('call_id', 'unknown')[:20]
    from_number = call_data.get('from_number', 'unknown')
    division = call_data.get('custom_analysis', {}).get('division', 'unknown')
    sentiment = call_data.get('custom_analysis', {}).get('caller_sentiment', 'unknown')
    escalation = call_data.get('custom_analysis', {}).get('escalation_required', False)

    logger.info(
        f"Call processed: {call_id}... | From: {from_number} | "
        f"Division: {division} | Sentiment: {sentiment} | Escalation: {escalation}"
    )
