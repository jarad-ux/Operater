"""
Configuration module for Retell Webhook Server.
Loads environment variables and defines application settings.
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file if present
load_dotenv()


class Config:
    """Application configuration loaded from environment variables."""

    # Flask Configuration
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")

    # Database Configuration
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///calls.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Application URL (for links in notifications)
    APP_URL = os.getenv("APP_URL", "http://localhost:5000")

    # Resend API Configuration
    RESEND_API_KEY = os.getenv("RESEND_API_KEY")
    RESEND_FROM_EMAIL = os.getenv("RESEND_FROM_EMAIL", "alerts@goecollc.com")

    # Twilio Configuration
    TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
    TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
    TWILIO_FROM_NUMBER = os.getenv("TWILIO_FROM_NUMBER")

    # Google Sheets Configuration (optional)
    GOOGLE_SHEETS_CREDENTIALS = os.getenv("GOOGLE_SHEETS_CREDENTIALS")

    # Logging Configuration
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

    # Email Recipients - All completed calls
    EMAIL_RECIPIENTS = [
        "Jarad@goecollc.com",
        "goeccoclimatecontrol@gmail.com",
        "jnsltiffany@gmail.com"
    ]

    # SMS Recipients - Escalations only
    SMS_RECIPIENTS = [
        {"name": "Marshall", "phone": "+18563132300"},
        {"name": "Tiffany", "phone": "+12407228261"}
    ]

    # Timezone for display
    DISPLAY_TIMEZONE = "US/Pacific"

    @classmethod
    def validate(cls):
        """Validate that required configuration is present."""
        errors = []

        if not cls.RESEND_API_KEY:
            errors.append("RESEND_API_KEY is required")
        if not cls.TWILIO_ACCOUNT_SID:
            errors.append("TWILIO_ACCOUNT_SID is required")
        if not cls.TWILIO_AUTH_TOKEN:
            errors.append("TWILIO_AUTH_TOKEN is required")
        if not cls.TWILIO_FROM_NUMBER:
            errors.append("TWILIO_FROM_NUMBER is required")

        return errors

    @classmethod
    def is_configured(cls):
        """Check if all required configuration is present."""
        return len(cls.validate()) == 0
