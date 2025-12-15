"""Database models for Retell Webhook Server."""

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

from models.call_log import CallLog

__all__ = ["db", "CallLog"]
