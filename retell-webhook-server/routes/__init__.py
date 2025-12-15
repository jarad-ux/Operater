"""Route blueprints for Retell Webhook Server."""

from routes.webhook import webhook_bp
from routes.dashboard import dashboard_bp

__all__ = ["webhook_bp", "dashboard_bp"]
