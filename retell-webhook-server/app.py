"""
Retell AI Webhook Server + Dashboard for Go Eco Climate Control.

This Flask application:
1. Receives webhook notifications from Retell AI when calls complete
2. Stores all call data in SQLite database
3. Sends email reports and SMS escalation alerts
4. Provides a web dashboard to view call history
5. Exports call logs to CSV and Google Sheets
"""

import os
from flask import Flask, jsonify
from datetime import datetime

from config import Config
from models import db
from utils.logger import setup_logger


def create_app(config_class=Config):
    """
    Application factory for creating Flask app instance.

    Args:
        config_class: Configuration class to use

    Returns:
        Flask application instance
    """
    app = Flask(__name__)

    # Load configuration
    app.config.from_object(config_class)

    # Initialize extensions
    db.init_app(app)

    # Setup logging
    logger = setup_logger("retell_webhook", config_class.LOG_LEVEL)

    # Register blueprints
    from routes.webhook import webhook_bp
    from routes.dashboard import dashboard_bp

    app.register_blueprint(webhook_bp)
    app.register_blueprint(dashboard_bp)

    # Create database tables
    with app.app_context():
        db.create_all()
        logger.info("Database tables created/verified")

    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({
            "error": "Not Found",
            "message": "The requested endpoint does not exist"
        }), 404

    @app.errorhandler(500)
    def internal_error(error):
        logger.error(f"Internal server error: {str(error)}", exc_info=True)
        return jsonify({
            "error": "Internal Server Error",
            "message": "An unexpected error occurred"
        }), 500

    # Template context processors
    @app.context_processor
    def utility_processor():
        """Add utility functions to template context."""
        return {
            'now': datetime.utcnow(),
            'min': min,
            'max': max
        }

    # Log startup info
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

    from services.email_service import EmailService
    from services.sms_service import SMSService
    from services.sheets_service import SheetsService

    email_service = EmailService()
    sms_service = SMSService()
    sheets_service = SheetsService()

    logger.info(f"Email service: {'configured' if email_service.is_configured() else 'NOT CONFIGURED'}")
    logger.info(f"SMS service: {'configured' if sms_service.is_configured() else 'NOT CONFIGURED'}")
    logger.info(f"Sheets service: {'configured' if sheets_service.is_configured() else 'NOT CONFIGURED'}")
    logger.info(f"Email recipients: {len(Config.EMAIL_RECIPIENTS)}")
    logger.info(f"SMS recipients: {len(Config.SMS_RECIPIENTS)}")
    logger.info("=" * 60)

    return app


# Create the application instance
app = create_app()


if __name__ == "__main__":
    # Run development server
    app.run(host="0.0.0.0", port=5000, debug=False)
